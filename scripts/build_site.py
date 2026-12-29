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
import struct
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


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="32" fill="#0A0A0A"/>
  <circle cx="32" cy="32" r="14" fill="none" stroke="#FFFFFF" stroke-width="3.5"/>
  <circle cx="32" cy="32" r="4.5" fill="#14B8A6"/>
</svg>"""


def build_favicon_ico() -> bytes:
    """Generate a valid 16x16 32-bit BGRA BMP-based .ico matching favicon.svg."""
    w, h = 16, 16
    pixels = bytearray()
    cx, cy = 7.5, 7.5
    # BMP pixel data is stored bottom-to-top
    for y in range(h - 1, -1, -1):
        for x in range(w):
            dx, dy = x - cx, y - cy
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= 1.65:
                # Teal dot #14B8A6 (BGRA)
                pixels.extend((0xA6, 0xB8, 0x14, 0xFF))
            elif 3.0 <= dist <= 4.3:
                # White ring #FFFFFF
                pixels.extend((0xFF, 0xFF, 0xFF, 0xFF))
            elif dist <= 7.8:
                # Dark badge #0A0A0A
                pixels.extend((0x0A, 0x0A, 0x0A, 0xFF))
            else:
                pixels.extend((0x00, 0x00, 0x00, 0x00))
    and_mask = bytes(4 * h)  # 16px row padded to 4 bytes
    bmp_info = struct.pack(
        "<IIIHHIIIIII",
        40,  # biSize
        w,
        h * 2,  # biHeight (XOR + AND)
        1,  # biPlanes
        32,  # biBitCount
        0,  # biCompression (BI_RGB)
        len(pixels) + len(and_mask),
        0,
        0,
        0,
        0,
    )
    dib = bmp_info + bytes(pixels) + and_mask
    ico_header = struct.pack("<HHH", 0, 1, 1)
    ico_entry = struct.pack(
        "<BBBBHHII",
        w,
        h,
        0,  # colors
        0,  # reserved
        1,  # planes
        32,  # bpp
        len(dib),
        6 + 16,  # offset to DIB
    )
    return ico_header + ico_entry + dib


def build_og_image_svg(item_count: int, cat_count: int, topic_count: int) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs>
    <pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse">
      <path d="M 60 0 L 0 0 0 60" fill="none" stroke="#E5E5EA" stroke-width="1"/>
    </pattern>
  </defs>
  <rect width="1200" height="630" fill="#FAFAFA"/>
  <rect width="1200" height="630" fill="url(#grid)" opacity="0.55"/>
  <rect x="64" y="64" width="1072" height="502" rx="32" fill="#FFFFFF" stroke="#E5E5EA" stroke-width="2"/>
  <g transform="translate(116, 120)">
    <rect width="72" height="72" rx="36" fill="#0A0A0A"/>
    <circle cx="36" cy="36" r="16" fill="none" stroke="#FFFFFF" stroke-width="4"/>
    <circle cx="36" cy="36" r="5" fill="#14B8A6"/>
  </g>
  <text x="212" y="168" font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="30" font-weight="600" letter-spacing="-0.03em" fill="#0A0A0A">One Nomad</text>
  <text x="116" y="302" font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="68" font-weight="700" letter-spacing="-0.045em" fill="#0A0A0A">Curated Websites,</text>
  <text x="116" y="376" font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="68" font-weight="700" letter-spacing="-0.045em" fill="#0F766E">Tools &amp; Apps.</text>
  <text x="116" y="438" font-family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="26" font-weight="400" fill="#64646D">Zero trackers · Instant local search · Swiss minimalist directory</text>
  <g transform="translate(116, 480)">
    <rect width="206" height="44" rx="22" fill="#0A0A0A"/>
    <text x="103" y="29" text-anchor="middle" font-family="JetBrains Mono, ui-monospace, monospace" font-size="18" font-weight="600" fill="#FFFFFF">{item_count:,} ENTRIES</text>
    <rect x="222" width="214" height="44" rx="22" fill="#F4F4F5" stroke="#E5E5EA" stroke-width="1.5"/>
    <text x="329" y="29" text-anchor="middle" font-family="JetBrains Mono, ui-monospace, monospace" font-size="18" font-weight="600" fill="#0A0A0A">{cat_count} CATEGORIES</text>
    <rect x="452" width="166" height="44" rx="22" fill="#CCFBF1"/>
    <text x="535" y="29" text-anchor="middle" font-family="JetBrains Mono, ui-monospace, monospace" font-size="18" font-weight="600" fill="#0F766E">{topic_count} TOPICS</text>
  </g>
</svg>"""


def build_manifest(item_count: int, cat_count: int) -> str:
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
            {
                "src": "favicon.svg",
                "sizes": "any",
                "type": "image/svg+xml",
                "purpose": "any maskable",
            }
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


def build_sw_js(cache_ver: str) -> str:
    return f"""/* One Nomad Service Worker — Cache-first shell, stale-while-revalidate data.json */
const CACHE_NAME = "onenomad-{cache_ver}";
const SHELL_ASSETS = [
  "./",
  "./index.html",
  "./favicon.svg",
  "./favicon.ico",
  "./manifest.webmanifest",
  "./og-image.svg",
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
  <meta property="og:image" content="https://aamirmanisa.github.io/onenomad/og-image.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="One Nomad — Curated Websites, Tools &amp; Apps">
  <meta name="twitter:description" content="Discover __ITEM_COUNT__ curated websites, apps, AI tools, and privacy picks.">
  <meta name="twitter:image" content="https://aamirmanisa.github.io/onenomad/og-image.png">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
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

    data_json = json.dumps({"topics": topics, "items": items}, ensure_ascii=False, separators=(",", ":"))
    cache_ver = hashlib.sha256((data_json + HTML_TEMPLATE + css + layout + app).encode("utf-8")).hexdigest()[:8]

    rendered_html = (
        HTML_TEMPLATE.replace("__DIRECTORY_CSS__", css).replace("__LAYOUT__", layout).replace("__APP__", app)
        .replace("__ITEM_COUNT__", html.escape(f"{item_count:,}"))
        .replace("__CAT_COUNT__", html.escape(str(cat_count)))
        .replace("__JSON_LD__", build_json_ld(items, cat_counts))
    )

    with open(os.path.join(OUT_DIR, "data.json"), "w", encoding="utf-8") as f:
        f.write(data_json)
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(rendered_html)
    with open(os.path.join(OUT_DIR, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON_SVG)
    with open(os.path.join(OUT_DIR, "favicon.ico"), "wb") as f:
        f.write(build_favicon_ico())
    with open(os.path.join(OUT_DIR, "og-image.svg"), "w", encoding="utf-8") as f:
        f.write(build_og_image_svg(item_count, cat_count, len(topics)))
    og_png_src = os.path.join(ROOT, "assets", "og-image.png")
    if os.path.exists(og_png_src):
        shutil.copy2(og_png_src, os.path.join(OUT_DIR, "og-image.png"))
    with open(os.path.join(OUT_DIR, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        f.write(build_manifest(item_count, cat_count))
    with open(os.path.join(OUT_DIR, "sw.js"), "w", encoding="utf-8") as f:
        f.write(build_sw_js(cache_ver))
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
