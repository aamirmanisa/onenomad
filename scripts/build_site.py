#!/usr/bin/env python3
"""Build Directory static web app for One Nomad from categories/*.md."""
from collections import Counter
from datetime import datetime, timezone
from email.utils import format_datetime
import glob
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
from urllib.parse import quote, urlparse
from xml.sax.saxutils import escape as xml_escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "site")
SITE_URL = "https://aamirmanisa.github.io/onenomad"
REPO_URL = "https://github.com/aamirmanisa/onenomad"
os.makedirs(OUT_DIR, exist_ok=True)


def clean_md_inline(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s.strip()


def parse_categories():
    items = []
    topics = []
    topic_files = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "categories", "*.md"))):
        rel_name = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
        topic = ""
        h2 = ""
        h3 = ""
        for line in lines:
            if line.startswith("# "):
                topic = line[2:].strip()
                if topic and topic not in topics:
                    topics.append(topic)
                if topic:
                    topic_files[topic] = rel_name
            elif line.startswith("## "):
                t = line[3:].strip()
                h2 = "" if t.lower() == "contents" else t
                h3 = ""
            elif line.startswith("### "):
                h3 = line[4:].strip()
            elif h2:
                m = re.match(r"^\s*[-*+]\s+\[([^\]]+)\]\((https?://[^)]+)\)(.*)$", line)
                if not m:
                    continue
                title = m.group(1).strip()
                url = m.group(2).strip()
                rest = m.group(3).strip()
                desc = clean_md_inline(re.sub(r"^[—–\-:]\s*", "", rest))
                host = urlparse(url).netloc.lower().removeprefix("www.")
                items.append({
                    "id": f"on-{len(items)}",
                    "t": title,
                    "u": url,
                    "d": desc,
                    "tp": topic,
                    "c": h2,
                    "s": h3,
                    "h": host,
                })
    return topics, items, topic_files


BRAND_FILES = (
    "favicon.svg", "favicon.ico", "apple-touch-icon.png",
    "icon-192.png", "icon-512.png", "og-image.png",
)


def publish_brand_assets() -> str:
    """Version shared images and icons together so cached URLs follow artwork changes."""
    digest = hashlib.sha256()
    for name in BRAND_FILES:
        source = Path(ROOT) / "assets" / name
        digest.update(source.read_bytes())
        shutil.copyfile(source, Path(OUT_DIR) / name)
    return digest.hexdigest()[:12]


def build_manifest(item_count: int, cat_count: int, brand_version: str) -> str:
    manifest = {
        "name": "One Nomad — Curated Directory",
        "short_name": "One Nomad",
        "description": f"directory of {item_count:,} curated websites, tools, and apps across {cat_count} categories.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "orientation": "any",
        "theme_color": "#0A0A0A",
        "background_color": "#FAFAFA",
        "categories": ["productivity", "utilities", "reference"],
        "icons": [
            {"src": f"icon-{size}.png?v={brand_version}", "sizes": f"{size}x{size}", "type": "image/png"}
            for size in (192, 512)
        ],
        "shortcuts": [
            {
                "name": "Collections",
                "short_name": "Collections",
                "description": "Browse curated subsets",
                "url": "./?view=collections",
            },
            {
                "name": "Saved Bookmarks",
                "short_name": "Saved",
                "description": "View your saved links",
                "url": "./?view=saved",
            },
        ],
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def build_sw_js(cache_ver: str, brand_version: str) -> str:
    return f"""/* One Nomad Service Worker — Cache-first shell, stale-while-revalidate data.json */
const CACHE_NAME = "onenomad-{cache_ver}";
const SHELL_ASSETS = [
  "./",
  "./index.html",
  "./favicon.svg?v={brand_version}",
  "./favicon.ico?v={brand_version}",
  "./apple-touch-icon.png?v={brand_version}",
  "./icon-192.png?v={brand_version}",
  "./icon-512.png?v={brand_version}",
  "./manifest.webmanifest",
];

self.addEventListener("install", (event) => {{
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS))
  );
}});

self.addEventListener("activate", (event) => {{
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k.startsWith("onenomad-") && k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
}});

self.addEventListener("message", (event) => {{
  if (event.data && event.data.type === "SKIP_WAITING") {{
    self.skipWaiting();
  }}
}});

self.addEventListener("fetch", (event) => {{
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Stale-while-revalidate for data.json
  if (url.pathname.endsWith("/data.json") || url.pathname === "/data.json") {{
    event.respondWith(
      caches.open(CACHE_NAME).then((cache) =>
        cache.match(req).then((cached) => {{
          const fetched = fetch(req).then((resp) => {{
            if (resp && resp.ok) cache.put(req, resp.clone());
            return resp;
          }}).catch(() => cached);
          return cached || fetched;
        }})
      )
    );
    return;
  }}

  // Cache-first for app shell and icons
  event.respondWith(
    caches.match(req).then((cached) => {{
      if (cached) return cached;
      return fetch(req).then((resp) => {{
        if (resp && resp.ok) {{
          const copy = resp.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        }}
        return resp;
      }});
    }})
  );
}});
"""


def build_llms_txt(topics, items, topic_counts, topic_files) -> str:
    cat_count = len({x["c"] for x in items})
    lines = [
        "# One Nomad",
        "",
        f"> A curated directory of {len(items):,} websites, open-source tools, apps, and brands across {cat_count} categories and {len(topics)} topics. Zero trackers, offline-ready, instant local search.",
        "",
        f"- Live app: {SITE_URL}/",
        f"- Full directory (Markdown): {SITE_URL}/llms-full.txt",
        f"- Structured JSON data: {SITE_URL}/data.json",
        f"- RSS feed: {SITE_URL}/feed.xml",
        f"- Source repository: {REPO_URL}",
        "",
        "## Topics",
        "",
    ]
    for tp in topics:
        fname = topic_files.get(tp, "")
        cnt = topic_counts.get(tp, 0)
        url = f"{REPO_URL}/blob/main/categories/{fname}" if fname else f"{SITE_URL}/?topic={quote(tp)}"
        lines.append(f"- [{tp}]({url}): {cnt:,} curated links")
    lines.append("")
    return "\n".join(lines)


def build_llms_full_txt(topics, items) -> str:
    by_topic = {}
    for it in items:
        by_topic.setdefault(it["tp"], {}).setdefault(it["c"], []).append(it)
    lines = [
        "# One Nomad — Full Curated Directory",
        "",
        f"> Complete listing of {len(items):,} curated HTTPS links organized by topic and category.",
        "",
    ]
    for tp in topics:
        lines.append(f"## {tp}")
        lines.append("")
        cats = by_topic.get(tp, {})
        for cat in sorted(cats.keys()):
            lines.append(f"### {cat}")
            lines.append("")
            for it in cats[cat]:
                if it["d"]:
                    lines.append(f"- [{it['t']}]({it['u']}) — {it['d']}")
                else:
                    lines.append(f"- [{it['t']}]({it['u']})")
            lines.append("")
    return "\n".join(lines)


def build_robots_txt() -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n"


def build_sitemap_xml(topics) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [
        (f"{SITE_URL}/", "weekly", "1.0"),
        (f"{SITE_URL}/?view=collections", "weekly", "0.8"),
        (f"{SITE_URL}/?view=saved", "monthly", "0.5"),
    ]
    for tp in topics:
        urls.append((f"{SITE_URL}/?topic={quote(tp)}", "weekly", "0.7"))
    body = []
    for loc, freq, prio in urls:
        body.append(
            f"  <url>\n"
            f"    <loc>{xml_escape(loc)}</loc>\n"
            f"    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{prio}</priority>\n"
            f"  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(body)
        + "\n</urlset>\n"
    )


def build_feed_xml(topics, items) -> str:
    now_rfc = format_datetime(datetime.now(timezone.utc))
    cat_counts = Counter(x["c"] for x in items)
    topic_counts = Counter(x["tp"] for x in items)
    entries = []
    for tp in topics:
        cnt = topic_counts.get(tp, 0)
        sample_cats = [c for c, _ in cat_counts.most_common() if any(x["tp"] == tp and x["c"] == c for x in items)][:4]
        desc = f"{cnt:,} curated links in {tp}." + (f" Top categories: {', '.join(sample_cats)}." if sample_cats else "")
        link = f"{SITE_URL}/?topic={quote(tp)}"
        entries.append(
            f"    <item>\n"
            f"      <title>{xml_escape(tp)} ({cnt:,} links)</title>\n"
            f"      <link>{xml_escape(link)}</link>\n"
            f"      <guid isPermaLink=\"true\">{xml_escape(link)}</guid>\n"
            f"      <pubDate>{now_rfc}</pubDate>\n"
            f"      <description>{xml_escape(desc)}</description>\n"
            f"    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        '  <channel>\n'
        '    <title>One Nomad — Curated Websites, Tools &amp; Apps</title>\n'
        f'    <link>{SITE_URL}/</link>\n'
        f'    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>\n'
        f'    <description>Topic index and highlights across {len(items):,} curated links in One Nomad.</description>\n'
        '    <language>en-us</language>\n'
        f'    <lastBuildDate>{now_rfc}</lastBuildDate>\n'
        + "\n".join(entries)
        + "\n  </channel>\n</rss>\n"
    )


def build_json_ld(items, cat_counts) -> str:
    top_cats = cat_counts.most_common(12)
    graph = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "One Nomad",
            "url": f"{SITE_URL}/",
            "description": f"A curated directory of {len(items):,} websites, open-source tools, apps, and brands across {len(cat_counts)} categories.",
            "potentialAction": {
                "@type": "SearchAction",
                "target": {
                    "@type": "EntryPoint",
                    "urlTemplate": f"{SITE_URL}/?q={{search_term_string}}",
                },
                "query-input": "required name=search_term_string",
            },
        },
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "Top Categories in One Nomad",
            "numberOfItems": len(top_cats),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "name": f"{cat} ({cnt:,})",
                    "url": f"{SITE_URL}/?cat={quote(cat)}",
                }
                for idx, (cat, cnt) in enumerate(top_cats)
            ],
        },
    ]
    return json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


HTML_TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <meta name="theme-color" content="#FAFAFA" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#0A0A0A" media="(prefers-color-scheme: dark)">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'self'; form-action 'self' https://github.com;">
  <script>
    try {
      const s = localStorage.getItem("color-scheme");
      if (s === "light" || s === "dark") document.querySelector('meta[name="color-scheme"]').content = s;
    } catch (_) {}
  </script>
  <title>One Nomad — Curated Websites, Tools &amp; Apps</title>
  <meta name="description" content="A curated directory of __ITEM_COUNT__ websites, open-source tools, apps, and brands across __CAT_COUNT__ categories.">
  <link rel="canonical" href="https://aamirmanisa.github.io/onenomad/">
  <link rel="manifest" href="manifest.webmanifest">
  <link rel="alternate" type="application/rss+xml" title="One Nomad RSS Feed" href="feed.xml">
  <meta property="og:title" content="One Nomad — Curated Websites, Tools &amp; Apps">
  <meta property="og:description" content="Discover __ITEM_COUNT__ curated websites, apps, AI tools, and privacy picks across __CAT_COUNT__ categories.">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://aamirmanisa.github.io/onenomad/">
  <meta property="og:site_name" content="One Nomad">
  <meta property="og:image" content="https://aamirmanisa.github.io/onenomad/og-image.png?v=__BRAND__">
  <meta property="og:image:type" content="image/png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="One Nomad — Curated websites, tools and apps. Four colorful geometric tiles.">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="One Nomad — Curated Websites, Tools &amp; Apps">
  <meta name="twitter:description" content="Discover __ITEM_COUNT__ curated websites, apps, AI tools, and privacy picks.">
  <meta name="twitter:image" content="https://aamirmanisa.github.io/onenomad/og-image.png?v=__BRAND__">
  <meta name="twitter:image:alt" content="One Nomad — Curated websites, tools and apps. Four colorful geometric tiles.">
  <link rel="icon" href="favicon.ico?v=__BRAND__" sizes="16x16 32x32 48x48">
  <link rel="icon" type="image/svg+xml" href="favicon.svg?v=__BRAND__" sizes="any">
  <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png?v=__BRAND__">
  <script type="application/ld+json">__JSON_LD__</script>
  <script type="speculationrules">
    {
      "prefetch": [
        {
          "source": "list",
          "urls": ["./?view=collections", "./?view=saved", "./data.json"],
          "eagerness": "moderate"
        }
      ]
    }
  </script>
  <style>
__DIRECTORY_CSS__
  </style>
</head>
<body>
__LAYOUT__
  <script>
__APP__
  </script>
</body>
</html>
"""


def main():
    assets = Path(ROOT) / "assets"
    css = (assets / "directory.css").read_text(encoding="utf-8")
    layout = (assets / "layout.html").read_text(encoding="utf-8")
    app = (assets / "directory.js").read_text(encoding="utf-8")
    topics, items, topic_files = parse_categories()
    assert len(items) > 3000, f"Unexpectedly few items: {len(items)}"
    assert all(x["u"].startswith("https://") for x in items), "Found non-HTTPS URL"

    cat_counts = Counter(x["c"] for x in items)
    topic_counts = Counter(x["tp"] for x in items)
    item_count = len(items)
    cat_count = len(cat_counts)

    brand_version = publish_brand_assets()
    data_json = json.dumps({"topics": topics, "items": items}, ensure_ascii=False, separators=(",", ":"))
    cache_ver = hashlib.sha256((data_json + HTML_TEMPLATE + css + layout + app + brand_version).encode("utf-8")).hexdigest()[:8]

    rendered_html = (
        HTML_TEMPLATE.replace("__DIRECTORY_CSS__", css).replace("__LAYOUT__", layout).replace("__APP__", app)
        .replace("__BRAND__", brand_version)
        .replace("__ITEM_COUNT__", html.escape(f"{item_count:,}"))
        .replace("__CAT_COUNT__", html.escape(str(cat_count)))
        .replace("__JSON_LD__", build_json_ld(items, cat_counts))
    )

    with open(os.path.join(OUT_DIR, "data.json"), "w", encoding="utf-8") as f:
        f.write(data_json)
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(rendered_html)
    with open(os.path.join(OUT_DIR, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        f.write(build_manifest(item_count, cat_count, brand_version))
    with open(os.path.join(OUT_DIR, "sw.js"), "w", encoding="utf-8") as f:
        f.write(build_sw_js(cache_ver, brand_version))
    with open(os.path.join(OUT_DIR, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(build_llms_txt(topics, items, topic_counts, topic_files))
    with open(os.path.join(OUT_DIR, "llms-full.txt"), "w", encoding="utf-8") as f:
        f.write(build_llms_full_txt(topics, items))
    with open(os.path.join(OUT_DIR, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(build_robots_txt())
    with open(os.path.join(OUT_DIR, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(build_sitemap_xml(topics))
    with open(os.path.join(OUT_DIR, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(build_feed_xml(topics, items))

    print(
        f"Built One Nomad Directory: {item_count} items across "
        f"{cat_count} categories / {len(topics)} topics (cache {cache_ver})"
    )


if __name__ == "__main__":
    main()
