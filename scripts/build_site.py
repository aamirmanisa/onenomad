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
        "description": f"Swiss-minimalist directory of {item_count:,} curated websites, tools, and apps across {cat_count} categories.",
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
        f"> A Swiss-minimalist curated directory of {len(items):,} websites, open-source tools, apps, and brands across {cat_count} categories and {len(topics)} topics. Zero trackers, offline-ready, instant local search.",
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
            "description": f"A Swiss-minimalist curated directory of {len(items):,} websites, open-source tools, apps, and brands across {len(cat_counts)} categories.",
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
  <meta name="description" content="A Swiss-minimalist curated directory of __ITEM_COUNT__ websites, open-source tools, apps, and brands across __CAT_COUNT__ categories.">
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
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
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
    @view-transition { navigation: auto; }

    :root {
      color-scheme: light dark;
      --bg: light-dark(#FFFFFF, #0A0A0A);
      --surface: light-dark(#F4F4F5, #141416);
      --surface-2: light-dark(#EAEAEF, #1E1E22);
      --ink: light-dark(#0A0A0A, #FAFAFA);
      --muted: light-dark(#64646D, #9B9BA6);
      --line: light-dark(#E5E5EA, #242429);
      --line-strong: light-dark(#D1D1D8, #35353C);
      --inv-bg: light-dark(#0A0A0A, #FFFFFF);
      --inv-ink: light-dark(#FFFFFF, #0A0A0A);
      --accent: light-dark(#0F766E, #2DD4BF);
      --accent-soft: light-dark(#CCFBF1, rgba(45, 212, 191, 0.14));
      --accent-ink: light-dark(#FFFFFF, #0A0A0A);
      --save: light-dark(#BE123C, #FB7185);
      --save-soft: light-dark(#FFE4E6, rgba(251, 113, 133, 0.16));
      --font: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
      --ease: cubic-bezier(0.23, 1, 0.32, 1);
    }
    @supports (color: contrast-color(red)) {
      :root {
        --accent-ink: contrast-color(var(--accent));
      }
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }

    [hidden] { display: none !important; }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--font);
      line-height: 1.45;
      -webkit-font-smoothing: antialiased;
    }

    /* Skip Link (visually hidden until focused) */
    .skip-link {
      position: fixed;
      top: 10px;
      left: 10px;
      z-index: 100;
      padding: 8px 14px;
      border-radius: 99px;
      background: var(--inv-bg);
      color: var(--inv-ink);
      font-size: 13px;
      font-weight: 600;
      text-decoration: none;
      transform: translateY(-200%);
      transition: transform 140ms var(--ease);
    }
    .skip-link:focus {
      transform: translateY(0);
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }

    /* Scroll-driven Reading Progress Bar */
    .scroll-progress {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      height: 2px;
      background: var(--accent);
      transform-origin: left center;
      transform: scaleX(0);
      z-index: 80;
      pointer-events: none;
    }
    @supports (animation-timeline: scroll()) {
      @keyframes grow-progress {
        from { transform: scaleX(0); }
        to { transform: scaleX(1); }
      }
      .scroll-progress {
        animation: grow-progress auto linear;
        animation-timeline: scroll(root block);
      }
    }

    /* Sticky Swiss Pill Navbar */
    .nav {
      position: sticky;
      top: 0;
      z-index: 30;
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 12px;
      padding: 12px 24px;
      background: color-mix(in srgb, var(--bg) 86%, transparent);
      backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--line);
    }
    .nav-left { display: flex; align-items: center; gap: 4px; }
    .nav-right { display: flex; align-items: center; justify-content: flex-end; gap: 6px; }
    .brand-mark {
      width: 32px;
      height: 32px;
      border-radius: 99px;
      margin-right: 6px;
      flex: none;
      display: block;
    }
    .npill {
      font: inherit;
      font-size: 13px;
      font-weight: 500;
      padding: 7px 12px;
      border-radius: 99px;
      border: 0;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
      text-decoration: none;
      white-space: nowrap;
      transition: background 140ms var(--ease), color 140ms var(--ease), transform 100ms var(--ease);
    }
    .npill:hover { color: var(--ink); background: var(--surface); }
    .npill:active { transform: scale(0.97); }
    .npill.active { background: var(--surface-2); color: var(--ink); font-weight: 600; }

    #shortcutsBtn { anchor-name: --shortcuts-btn; }

    .cmd-trig {
      display: inline-flex;
      align-items: center;
      justify-content: space-between;
      gap: 18px;
      min-width: 240px;
      padding: 7px 10px 7px 15px;
      border-radius: 99px;
      border: 1px solid var(--line);
      background: var(--surface);
      color: var(--muted);
      font: inherit;
      font-size: 13px;
      cursor: pointer;
      transition: border-color 140ms var(--ease);
    }
    .cmd-trig:hover { border-color: var(--line-strong); color: var(--ink); }
    .kbd {
      font-family: var(--mono);
      font-size: 11px;
      padding: 2px 6px;
      border-radius: 6px;
      border: 1px solid var(--line);
      background: var(--bg);
      color: var(--muted);
    }
    .cta {
      border: 0;
      background: var(--inv-bg);
      color: var(--inv-ink);
      font: inherit;
      font-size: 13px;
      font-weight: 600;
      padding: 7px 14px;
      border-radius: 99px;
      cursor: pointer;
      text-decoration: none;
      white-space: nowrap;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: opacity 140ms var(--ease), transform 100ms var(--ease);
    }
    .cta:hover { opacity: 0.88; }
    .cta:active { transform: scale(0.97); }
    .cta-accent { background: var(--accent); color: var(--accent-ink); }

    /* Centered Hero */
    .hero {
      max-width: 820px;
      margin: 0 auto;
      padding: 52px 20px 28px;
      text-align: center;
    }
    .hero h1 {
      margin: 0;
      font-size: clamp(2.25rem, 5.2vw, 3.7rem);
      font-weight: 600;
      letter-spacing: -0.045em;
      line-height: 1.04;
      text-wrap: balance;
    }
    .hero p {
      margin: 14px auto 26px;
      color: var(--muted);
      font-size: 16px;
      max-width: 540px;
      text-wrap: pretty;
    }
    h2 { text-wrap: balance; }
    .prompt-bar {
      display: flex;
      align-items: center;
      gap: 8px;
      max-width: 600px;
      margin: 0 auto;
      padding: 7px 7px 7px 20px;
      border-radius: 99px;
      border: 1px solid var(--line);
      background: var(--surface);
      box-shadow: 0 6px 24px rgba(0, 0, 0, 0.04);
      transition: border-color 140ms var(--ease), box-shadow 140ms var(--ease);
    }
    .prompt-bar:focus-within {
      border-color: var(--line-strong);
      box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08);
    }
    .prompt-bar input {
      flex: 1;
      min-width: 0;
      border: 0;
      background: transparent;
      color: var(--ink);
      font: inherit;
      font-size: 15px;
      outline: none;
    }
    .clear-x {
      border: 0;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
      width: 28px;
      height: 28px;
      border-radius: 99px;
      font-size: 14px;
    }
    .clear-x:hover { background: var(--surface-2); color: var(--ink); }
    .submit-arrow {
      width: 38px;
      height: 38px;
      border-radius: 99px;
      border: 0;
      background: var(--inv-bg);
      color: var(--inv-ink);
      font-size: 18px;
      cursor: pointer;
      flex: none;
      display: grid;
      place-items: center;
    }
    .suggestions {
      display: flex;
      justify-content: center;
      gap: 6px;
      flex-wrap: wrap;
      margin-top: 14px;
    }
    .sug {
      font: inherit;
      font-size: 12px;
      font-weight: 500;
      padding: 5px 11px;
      border-radius: 99px;
      border: 1px solid var(--line);
      background: transparent;
      color: var(--muted);
      cursor: pointer;
      transition: 140ms var(--ease);
    }
    .sug:hover { border-color: var(--line-strong); color: var(--ink); background: var(--surface); }

    /* Collections Shelf */
    .shell { max-width: 1380px; margin: 0 auto; padding: 0 24px; }
    .collections-sec { padding-top: 14px; padding-bottom: 60px; }
    .col-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin-top: 16px;
    }
    .col-card {
      text-align: left;
      border: 1px solid var(--line);
      background: var(--surface);
      border-radius: 16px;
      padding: 20px;
      cursor: pointer;
      color: inherit;
      font: inherit;
      display: flex;
      flex-direction: column;
      gap: 8px;
      transition: border-color 140ms var(--ease), transform 140ms var(--ease);
    }
    .col-card:hover { border-color: var(--accent); transform: translateY(-2px); }
    .col-card h3 { margin: 0; font-size: 17px; font-weight: 600; letter-spacing: -0.02em; text-wrap: balance; }
    .col-card p { margin: 0; font-size: 13px; color: var(--muted); text-wrap: pretty; }
    .col-count { font-family: var(--mono); font-size: 11px; color: var(--accent); font-weight: 600; }

    /* Secondary Toolbar */
    .toolbar {
      max-width: 1380px;
      margin: 0 auto;
      padding: 12px 24px 14px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .pills {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      scrollbar-width: none;
      flex: 1;
      min-width: 180px;
      padding-right: 28px;
      mask-image: linear-gradient(to right, #000 92%, transparent);
    }
    .pills::-webkit-scrollbar { display: none; }
    .cpill {
      flex: none;
      font: inherit;
      font-size: 13px;
      font-weight: 500;
      padding: 7px 13px;
      border-radius: 99px;
      border: 0;
      background: var(--surface);
      color: var(--muted);
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: 140ms var(--ease);
    }
    .cpill:hover { color: var(--ink); background: var(--surface-2); }
    .cpill.active { background: var(--inv-bg); color: var(--inv-ink); }
    .cpill .cnt { font-family: var(--mono); font-size: 11px; opacity: 0.65; }
    .bar-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; max-width: 100%; min-width: 0; font-size: 13px; color: var(--muted); font-variant-numeric: tabular-nums; }
    .saved-tools { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 4px; max-width: 100%; }
    .seg { display: inline-flex; background: var(--surface); padding: 3px; border-radius: 99px; border: 1px solid var(--line); }
    .seg button {
      border: 0;
      background: transparent;
      color: var(--muted);
      font: inherit;
      font-size: 12px;
      font-weight: 600;
      padding: 5px 10px;
      border-radius: 99px;
      cursor: pointer;
    }
    .seg button.active { background: var(--bg); color: var(--ink); box-shadow: 0 1px 2px rgba(0,0,0,0.08); }

    /* Expandable Refine Drawer with @starting-style */
    .refine {
      max-width: 1380px;
      margin: 0 auto 14px;
      padding: 0 24px;
      opacity: 1;
      transform: translateY(0);
      transition: opacity 180ms var(--ease), transform 180ms var(--ease), display 180ms;
      transition-behavior: allow-discrete;
    }
    @starting-style {
      .refine { opacity: 0; transform: translateY(-6px); }
    }
    .refine[hidden] { opacity: 0; transform: translateY(-6px); }
    .refine-inner {
      padding: 14px 18px;
      border-radius: 16px;
      border: 1px solid var(--line);
      background: var(--surface);
      display: flex;
      gap: 14px;
      flex-wrap: wrap;
      align-items: center;
    }
    .refine-inner label {
      font-size: 12px;
      font-weight: 600;
      color: var(--muted);
      display: inline-flex;
      align-items: center;
      gap: 7px;
    }
    .refine-inner select {
      font: inherit;
      font-size: 13px;
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: var(--bg);
      color: var(--ink);
      max-width: 220px;
    }

    /* Swiss Gallery Grid with Container Queries */
    .grid-wrap {
      max-width: 1380px;
      margin: 0 auto;
      padding: 0 24px 36px;
      container-type: inline-size;
      container-name: grid-wrap;
    }
    .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
    .grid.cols2 { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
    .grid.cols2 article.card { aspect-ratio: auto; min-height: 230px; }
    .grid.list-view {
      grid-template-columns: 1fr;
      gap: 0;
      border: 1px solid var(--line);
      border-radius: 16px;
      overflow: hidden;
      background: var(--surface);
    }

    article.card {
      position: relative;
      aspect-ratio: 16 / 10;
      border-radius: 16px;
      overflow: hidden;
      border: 1px solid var(--line);
      background: var(--surface);
      padding: 20px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      cursor: pointer;
      content-visibility: auto;
      contain-intrinsic-size: 0 230px;
      view-transition-class: card;
      transition: transform 180ms var(--ease), border-color 180ms var(--ease);
    }
    @container grid-wrap (max-width: 720px) {
      article.card { padding: 16px; }
      .card-title { font-size: 16.5px; }
    }
    article.card:hover { transform: translateY(-2px); border-color: var(--line-strong); }
    article.card:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .card-glow { position: absolute; inset: 0; opacity: 0.14; pointer-events: none; }
    .card-head { position: relative; display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
    .fav {
      width: 38px;
      height: 38px;
      border-radius: 11px;
      background: var(--bg);
      border: 1px solid var(--line);
      display: grid;
      place-items: center;
      font-weight: 700;
      font-size: 14px;
      overflow: hidden;
      flex: none;
    }
    .fav svg { width: 100%; height: 100%; display: block; }
    .card-actions {
      display: flex;
      gap: 6px;
      opacity: 0;
      transform: translateY(-4px);
      transition: opacity 150ms var(--ease), transform 150ms var(--ease);
    }
    article.card:hover .card-actions,
    article.card:focus-within .card-actions,
    article.card.is-saved .card-actions { opacity: 1; transform: none; }
    .fab {
      width: 32px;
      height: 32px;
      border-radius: 99px;
      border: 1px solid var(--line);
      background: var(--bg);
      color: var(--ink);
      cursor: pointer;
      display: grid;
      place-items: center;
      font-size: 13px;
      text-decoration: none;
      transition: 120ms var(--ease);
    }
    .fab:hover { border-color: var(--line-strong); transform: scale(1.06); }
    .fab.saved { background: var(--save-soft); border-color: var(--save); color: var(--save); }
    .card-body { position: relative; margin-top: auto; padding-top: 12px; }
    .card-title { margin: 0 0 6px; font-size: 19px; font-weight: 600; letter-spacing: -0.025em; line-height: 1.2; }
    .card-desc {
      margin: 0;
      font-size: 13px;
      color: var(--muted);
      text-wrap: pretty;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .card-meta { position: relative; display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 14px; }
    .pill-tag {
      background: var(--bg);
      border: 1px solid var(--line);
      padding: 3px 10px;
      border-radius: 99px;
      font-size: 11px;
      font-weight: 600;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 195px;
    }
    .domain { font-family: var(--mono); font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

    /* Compact List View */
    .grid.list-view article.card {
      aspect-ratio: auto;
      border: 0;
      border-bottom: 1px solid var(--line);
      border-radius: 0;
      padding: 12px 18px;
      flex-direction: row;
      align-items: center;
      gap: 14px;
      content-visibility: visible;
      contain-intrinsic-size: auto;
    }
    .grid.list-view article.card:last-child { border-bottom: 0; }
    .grid.list-view article.card:hover { transform: none; background: var(--surface-2); }
    .grid.list-view .card-glow { display: none; }
    .grid.list-view .card-head { display: contents; }
    .grid.list-view .fav { order: 0; }
    .grid.list-view .card-actions { opacity: 1; transform: none; order: 3; margin-left: 8px; flex: none; }
    .grid.list-view .card-body { order: 1; margin-top: 0; padding-top: 0; flex: 1; min-width: 0; display: flex; gap: 14px; align-items: center; }
    .grid.list-view .card-title { margin: 0; font-size: 14.5px; min-width: 190px; max-width: 240px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .grid.list-view .card-desc { -webkit-line-clamp: 1; flex: 1; }
    .grid.list-view .card-meta { order: 2; margin-top: 0; flex: none; }
    .grid.list-view .domain { display: none; }

    .load-wrap { display: flex; justify-content: center; padding: 16px 0 40px; gap: 10px; }
    .empty {
      grid-column: 1 / -1;
      text-align: center;
      padding: 64px 20px;
      border: 1px dashed var(--line-strong);
      border-radius: 16px;
      color: var(--muted);
    }

    /* Footer with signature ghost wordmark */
    footer.site-footer {
      border-top: 1px solid var(--line);
      padding: 28px 24px 0;
      max-width: 1380px;
      margin: 0 auto;
      overflow: hidden;
    }
    .foot-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
      font-size: 13px;
      color: var(--muted);
    }
    .foot-row a { color: var(--ink); text-decoration: none; font-weight: 500; }
    .foot-row a:hover { color: var(--accent); }
    .ghost-word {
      font-size: clamp(3.5rem, 15vw, 13rem);
      font-weight: 700;
      letter-spacing: -0.055em;
      line-height: 0.8;
      text-align: center;
      color: var(--ink);
      opacity: 0.045;
      user-select: none;
      margin-top: 24px;
      pointer-events: none;
    }

    /* Native Popover: Keyboard Shortcuts */
    .shortcuts-pop {
      margin: 0;
      padding: 16px 18px;
      border: 1px solid var(--line-strong);
      border-radius: 16px;
      background: var(--bg);
      color: var(--ink);
      width: min(calc(100vw - 24px), 290px);
      max-height: calc(100dvh - 80px);
      overflow-y: auto;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.22);
      position: fixed;
      top: 60px;
      right: 12px;
      opacity: 0;
      transform: translateY(-6px) scale(0.98);
      transition: opacity 160ms var(--ease), transform 160ms var(--ease), overlay 160ms, display 160ms;
      transition-behavior: allow-discrete;
    }
    .shortcuts-pop:popover-open {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
    @starting-style {
      .shortcuts-pop:popover-open {
        opacity: 0;
        transform: translateY(-6px) scale(0.98);
      }
    }
    @supports (anchor-name: --a) {
      .shortcuts-pop {
        position-anchor: --shortcuts-btn;
        top: calc(anchor(bottom) + 8px);
        right: max(12px, anchor(right));
        left: auto;
      }
    }
    .shortcuts-pop h3 { margin: 0 0 10px; font-size: 13px; font-weight: 600; letter-spacing: -0.01em; }
    .sc-list { display: flex; flex-direction: column; gap: 8px; margin: 0; padding: 0; list-style: none; }
    .sc-list li { display: flex; align-items: center; justify-content: space-between; font-size: 12.5px; color: var(--muted); }

    /* Modals with @starting-style + allow-discrete */
    dialog {
      border: 1px solid var(--line-strong);
      border-radius: 20px;
      background: var(--bg);
      color: var(--ink);
      padding: 0;
      width: min(92vw, 680px);
      max-height: 90dvh;
      overflow-y: auto;
      box-shadow: 0 32px 80px rgba(0, 0, 0, 0.32);
      opacity: 0;
      transform: translateY(10px) scale(0.98);
      transition: opacity 200ms var(--ease), transform 200ms var(--ease), overlay 200ms, display 200ms;
      transition-behavior: allow-discrete;
    }
    dialog[open] {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
    @starting-style {
      dialog[open] {
        opacity: 0;
        transform: translateY(10px) scale(0.98);
      }
    }
    dialog::backdrop {
      background: rgba(0, 0, 0, 0);
      backdrop-filter: blur(0px);
      transition: background 200ms var(--ease), backdrop-filter 200ms var(--ease), overlay 200ms, display 200ms;
      transition-behavior: allow-discrete;
    }
    dialog[open]::backdrop {
      background: rgba(0, 0, 0, 0.5);
      backdrop-filter: blur(6px);
    }
    @starting-style {
      dialog[open]::backdrop {
        background: rgba(0, 0, 0, 0);
        backdrop-filter: blur(0px);
      }
    }
    dialog.cmd { width: min(92vw, 600px); overflow: hidden; }
    dialog.cmd[open] { display: flex; flex-direction: column; max-height: 90dvh; }
    .cmd-bar { display: flex; align-items: center; border-bottom: 1px solid var(--line); flex: none; }
    .cmd-input {
      flex: 1;
      min-width: 0;
      border: 0;
      background: transparent;
      color: var(--ink);
      font: inherit;
      font-size: 16px;
      padding: 14px 18px;
      outline: none;
    }
    .cmd-ai-btn {
      margin-right: 12px;
      padding: 5px 11px;
      border-radius: 99px;
      border: 1px solid var(--accent);
      background: var(--accent-soft);
      color: var(--accent);
      font: inherit;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
    }
    .cmd-ai-out {
      margin: 8px 12px 0;
      padding: 10px 12px;
      border-radius: 10px;
      border: 1px solid var(--line);
      background: var(--surface);
      font-size: 13px;
      color: var(--ink);
      white-space: pre-wrap;
      max-height: 28dvh;
      overflow-y: auto;
    }
    .cmd-list { flex: 1; min-height: 0; max-height: min(390px, 60dvh); overflow-y: auto; padding: 8px; }
    .cmd-item {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 10px 12px;
      border-radius: 11px;
      cursor: pointer;
      color: inherit;
      text-decoration: none;
      border: 0;
      background: transparent;
      width: 100%;
      text-align: left;
      font: inherit;
    }
    .cmd-item:hover, .cmd-item.sel { background: var(--surface); }
    .cmd-foot { flex: none; padding: 10px 16px; border-top: 1px solid var(--line); font-family: var(--mono); font-size: 11px; color: var(--muted); display: flex; gap: 14px; flex-wrap: wrap; }

    .m-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--line); gap: 8px; flex-wrap: wrap; }
    .m-head > div { flex-wrap: wrap; }
    .m-body { padding: 20px; }
    .m-tabs { display: flex; gap: 6px; margin-bottom: 16px; flex-wrap: wrap; }
    .m-pre { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 14px; font-family: var(--mono); font-size: 12px; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere; margin: 0 0 12px; }
    .kv { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; margin-top: 18px; }
    .kv-cell { min-width: 0; padding: 10px 12px; border-radius: 11px; border: 1px solid var(--line); background: var(--surface); overflow-wrap: anywhere; }
    .kv-cell span { display: block; font-family: var(--mono); font-size: 10px; color: var(--muted); margin-bottom: 3px; }
    .kv-cell strong { font-size: 13px; overflow-wrap: anywhere; }
    .field { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; font-size: 13px; font-weight: 600; }
    .field input, .field textarea, .field select { font: inherit; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--line); background: var(--surface); color: var(--ink); }
    .field-err { font-size: 12px; color: var(--save); margin-top: -6px; margin-bottom: 10px; }

    .toast {
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%) translateY(14px);
      padding: 9px 16px;
      border-radius: 99px;
      background: var(--inv-bg);
      color: var(--inv-ink);
      font-size: 13px;
      font-weight: 600;
      opacity: 0;
      pointer-events: none;
      display: inline-flex;
      align-items: center;
      gap: 10px;
      transition: opacity 180ms var(--ease), transform 180ms var(--ease), display 180ms;
      transition-behavior: allow-discrete;
      z-index: 60;
    }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); pointer-events: auto; }
    @starting-style {
      .toast.show { opacity: 0; transform: translateX(-50%) translateY(14px); }
    }
    .toast button {
      border: 0;
      border-radius: 99px;
      padding: 3px 9px;
      background: var(--accent);
      color: var(--accent-ink);
      font: inherit;
      font-size: 11px;
      font-weight: 700;
      cursor: pointer;
    }

    .mobile-search { display: none; }

    @media (max-width: 980px) {
      .nav { grid-template-columns: auto 1fr auto; padding: 10px 16px; gap: 8px; }
      .nav-left a[href*="Products"] { display: none; }
      .cmd-trig { min-width: 0; width: 100%; max-width: 280px; justify-self: center; gap: 10px; padding: 7px 10px 7px 13px; }
      .grid, .grid.cols2, .col-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 680px) {
      .nav { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; gap: 6px; overflow: hidden; }
      .nav-left { gap: 4px; min-width: 0; overflow-x: auto; scrollbar-width: none; }
      .nav-left::-webkit-scrollbar { display: none; }
      .nav-right { gap: 4px; flex: none; }
      .nav .npill { padding: 6px 9px; font-size: 12px; }
      .cmd-trig, .nav-left a[href*="Products"], #submitNavBtn, #surpriseBtn, #shortcutsBtn, #col2, #col3 { display: none; }
      .hero { padding: 30px 16px 18px; }
      .hero p { font-size: 14px; margin: 10px auto 18px; }
      .suggestions { display: none; }
      .toolbar, .grid-wrap, .refine, .shell { padding-left: 16px; padding-right: 16px; }
      .grid, .grid.cols2, .col-grid { grid-template-columns: 1fr; }
      article.card { aspect-ratio: auto; min-height: 180px; }
      .card-actions { opacity: 1; transform: none; }
      .toast { bottom: calc(74px + env(safe-area-inset-bottom, 0px)); max-width: calc(100vw - 32px); }
      .mobile-search {
        display: flex;
        position: fixed;
        bottom: calc(14px + env(safe-area-inset-bottom, 0px));
        left: calc(16px + env(safe-area-inset-left, 0px));
        right: calc(16px + env(safe-area-inset-right, 0px));
        z-index: 35;
        align-items: center;
        justify-content: space-between;
        padding: 12px 18px;
        border-radius: 99px;
        background: color-mix(in srgb, var(--surface) 88%, transparent);
        backdrop-filter: blur(14px);
        border: 1px solid var(--line-strong);
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        color: var(--muted);
        font: inherit;
        font-size: 14px;
        cursor: pointer;
      }
      footer.site-footer { padding-bottom: calc(82px + env(safe-area-inset-bottom, 0px)); }
    }
    @media (max-width: 380px) {
      .nav { padding: 8px 8px; gap: 4px; }
      .brand-mark { width: 26px; height: 26px; margin-right: 2px; }
      .nav-left { gap: 2px; }
      .nav .npill { padding: 5px 7px; font-size: 11.5px; }
      .toolbar, .grid-wrap, .refine, .shell { padding-left: 12px; padding-right: 12px; }
      .m-head { padding: 12px; }
      .m-body { padding: 16px; }
    }
    @media (prefers-reduced-transparency: reduce) {
      .nav, .mobile-search { backdrop-filter: none; background: var(--bg); }
      dialog[open]::backdrop { backdrop-filter: none; background: rgba(0, 0, 0, 0.72); }
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { transition: none !important; animation: none !important; scroll-behavior: auto !important; }
    }
__DIRECTORY_CSS__
  </style>
</head>
<body>
  <a class="skip-link" href="#mainContent">Skip to content</a>
  <div class="scroll-progress" aria-hidden="true"></div>

  <nav class="nav" aria-label="Primary">
    <div class="nav-left">
      <a class="wordmark" href="./">One Nomad</a>
      <button type="button" class="npill active" data-view-tab="directory">Directory</button>
      <button type="button" class="npill" data-view-tab="collections">Collections</button>
      <button type="button" class="npill" data-view-tab="saved" id="savedNav">Saved (0)</button>
      <a class="npill" href="https://aamirmanisa.github.io/Products/">Products ↗</a>
    </div>
    <button type="button" class="cmd-trig" id="cmdBtn"><span>Search directory…</span><kbd class="kbd">⌘K</kbd></button>
    <div class="nav-right">
      <button type="button" class="npill" id="shortcutsBtn" popovertarget="shortcutsPop" aria-label="Keyboard shortcuts" title="Keyboard shortcuts (?)">?</button>
      <button type="button" class="npill" id="themeBtn" aria-label="Toggle color scheme" title="Toggle theme"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg></button>
      <button type="button" class="npill" id="submitNavBtn">+ Submit</button>
      <button type="button" class="cta" id="surpriseBtn">Random</button>
    </div>
  </nav>

  <div id="shortcutsPop" class="shortcuts-pop" popover>
    <h3>Keyboard Shortcuts</h3>
    <ul class="sc-list">
      <li><span>Quick search</span><kbd class="kbd">⌘K</kbd></li>
      <li><span>Focus search</span><kbd class="kbd">/</kbd></li>
      <li><span>Prev / Next in modal</span><kbd class="kbd">← / →</kbd></li>
      <li><span>Random pick</span><kbd class="kbd">R</kbd></li>
      <li><span>Shortcuts help</span><kbd class="kbd">?</kbd></li>
      <li><span>Close dialog</span><kbd class="kbd">Esc</kbd></li>
    </ul>
  </div>

  <section class="hero" id="heroSec">
    <div class="intro">
    <span class="edition">One Nomad   /   Web directory</span>
    <h1>Explore the web.</h1>
    <p id="heroSub">Loading curated websites, open-source apps, AI tools, and brands…</p>
    <form class="prompt-bar" id="heroForm">
      <input id="heroQ" type="search" placeholder="Search sites or tools…" autocomplete="off" aria-label="Search directory">
      <button type="button" class="clear-x" id="clearQ" hidden aria-label="Clear search">✕</button>
      <button type="submit" class="submit-arrow" aria-label="Search">→</button>
    </form>
    <div class="suggestions" id="suggestions">
      <button type="button" class="sug" data-q="AI coding">AI coding</button>
      <button type="button" class="sug" data-q="self-hosted">Self-hosted</button>
      <button type="button" class="sug" data-q="privacy VPN">Privacy &amp; VPN</button>
      <button type="button" class="sug" data-q="open-source">Open source</button>
      <button type="button" class="sug" data-q="travel">Travel deals</button>
    </div>
    </div>
    <div class="illustration"><svg viewBox="0 0 470 290" aria-hidden="true"><g transform="translate(240,146) rotate(24)" stroke="#c4caff" fill="none" stroke-width="1.5">
<circle r="125" fill="#303ee0"/><ellipse rx="22" ry="125"/><ellipse rx="51" ry="125"/><ellipse rx="79" ry="125"/><ellipse rx="103" ry="125"/><ellipse rx="119" ry="125"/><ellipse cy="-120" rx="35.0" ry="4.9"/><ellipse cy="-90" rx="86.7" ry="12.1"/><ellipse cy="-60" rx="109.7" ry="15.4"/><ellipse cy="-30" rx="121.3" ry="17.0"/><ellipse cy="0" rx="125.0" ry="17.5"/><ellipse cy="30" rx="121.3" ry="17.0"/><ellipse cy="60" rx="109.7" ry="15.4"/><ellipse cy="90" rx="86.7" ry="12.1"/><ellipse cy="120" rx="35.0" ry="4.9"/></g>
<g transform="translate(240,146) rotate(-23)" fill="none" stroke="#dbff6c">
<path d="M-116 -47C-264 -25 -257 57 0 57S265 -30 116 -47" stroke-width="4"/>
<circle cx="-168" cy="33" r="10" fill="#dbff6c"/></g>
<path fill="#dbff6c" d="M354 28Q357 78 402 79Q357 82 354 130Q351 82 306 79Q351 76 354 28M89 38Q90 61 112 62Q90 63 89 86Q88 63 66 62Q88 61 89 38"/></svg></div>
  </section>

  <section class="shell collections-sec" id="collectionsSec" hidden>
    <h2 style="margin:8px 0 4px;font-size:24px;letter-spacing:-0.03em">Curated Collections</h2>
    <p style="margin:0;color:var(--muted);font-size:14px">Jump straight into hand-picked subsets across One Nomad.</p>
    <div class="col-grid" id="colGrid"></div>
  </section>

  <div id="dirWrap">
    <aside class="rail"><h2>Topics</h2><div class="pills" id="topicPills" role="group" aria-label="Filter by topic"></div></aside>
    <select id="jump" aria-label="Topics"></select>
    <div class="toolbar">
      <div class="bar-right">
        <span id="countTxt" aria-live="polite">0 entries</span>
        <div class="saved-tools" id="savedTools" hidden>
          <button type="button" class="npill" id="exportSavedBtn">Copy saved MD</button>
          <button type="button" class="npill" id="exportJsonBtn">Export JSON</button>
          <button type="button" class="npill" id="importJsonBtn">Import JSON</button>
          <input type="file" id="importJsonInput" accept="application/json,.json" hidden>
        </div>
        <div class="seg" role="group" aria-label="Grid density">
          <button type="button" id="colCards" class="active">Cards</button>
          <button type="button" id="col2">2 col</button>
          <button type="button" id="col3" class="active">3 col</button>
          <button type="button" id="colList">List</button>
        </div>
        <button type="button" class="npill" id="refineBtn" aria-expanded="false" aria-controls="refinePanel">Filters</button>
        <div class="tools">
          <button id="shuffle">Shuffle</button>
          <button id="shareView">Copy view link</button>
          <button id="pinSearch" hidden>Save search</button>
          <button id="resetBtn" hidden>Reset filters</button>
        </div>
        <div class="tools" id="pins"></div>
      </div>
    </div>

    <div class="refine" id="refinePanel" hidden>
      <div class="refine-inner">
        <label>Category <select id="catSelect"><option value="">All categories</option></select></label>
        <label id="subWrap" hidden>Subsection <select id="subSelect"><option value="">All subsections</option></select></label>
        <label>Sort
          <select id="sortSelect">
            <option value="diverse">Curated mix</option>
            <option value="az">A → Z</option>
            <option value="za">Z → A</option>
            <option value="cat">Category</option>
          </select>
        </label>

      </div>
    </div>

    <main class="grid-wrap" id="mainContent">
      <div class="grid" id="grid" aria-live="polite"></div>
      <div class="load-wrap">
        <button type="button" class="cta" id="moreBtn" hidden>Show more</button>
      </div>
    </main>
  </div>

  <footer class="site-footer">
    <div class="foot-row">
      <span>Built directly from <code>categories/*.md</code> · Zero trackers, instant local search.</span>
      <div style="display:flex;gap:14px;flex-wrap:wrap;align-items:center">
        <button type="button" class="npill" popovertarget="shortcutsPop" style="padding:2px 8px">Shortcuts (?)</button>
        <a href="feed.xml">RSS</a>
        <a href="llms.txt">llms.txt</a>
        <a href="https://aamirmanisa.github.io/Products/">Products (BIFL)</a>
        <a href="https://github.com/aamirmanisa/onenomad">GitHub</a>
        <a href="https://github.com/aamirmanisa/onenomad/blob/main/CONTRIBUTING.md">Contributing</a>
        <a href="https://github.com/aamirmanisa/onenomad/blob/main/DESIGN.md">DESIGN.md</a>
      </div>
    </div>
    <div class="ghost-word" aria-hidden="true">One Nomad</div>
  </footer>

  <button type="button" class="mobile-search" id="mobileCmd"><span>Search One Nomad…</span><kbd class="kbd">⌘K</kbd></button>

  <dialog class="cmd" id="cmdModal" aria-label="Quick search">
    <div class="cmd-bar">
      <input class="cmd-input" id="cmdInput" aria-label="Quick search" placeholder="Jump to any website, tool, or category…" autocomplete="off">
      <button type="button" class="cmd-ai-btn" id="cmdAiBtn" hidden>Ask AI</button>
    </div>
    <div class="cmd-ai-out" id="cmdAiOut" hidden></div>
    <div class="cmd-list" id="cmdList"></div>
    <div class="cmd-foot"><span>↑↓ navigate</span><span>↵ open</span><span>esc close</span></div>
  </dialog>

  <dialog id="detailModal" aria-labelledby="dTitle">
    <div class="m-head">
      <div style="display:flex;gap:6px">
        <button type="button" class="npill" id="prevBtn">← Prev</button>
        <button type="button" class="npill" id="nextBtn">Next →</button>
      </div>
      <div style="display:flex;gap:6px">
        <button type="button" class="npill" id="dShare">Share</button>
        <button type="button" class="npill" id="dSave">Save</button>
        <a class="cta" id="dVisit" target="_blank" rel="noopener noreferrer">Visit ↗</a>
        <button type="button" class="npill" id="dClose" aria-label="Close">✕</button>
      </div>
    </div>
    <div class="m-body">
      <div class="m-tabs">
        <button type="button" class="npill active" data-tab="overview">Overview</button>
        <button type="button" class="npill" data-tab="md">Markdown</button>
        <button type="button" class="npill" data-tab="json">JSON</button>
      </div>
      <div id="tabContent"></div>
    </div>
  </dialog>

  <dialog id="submitModal" aria-labelledby="subTitle">
    <div class="m-head">
      <strong id="subTitle">Submit a website or tool</strong>
      <button type="button" class="npill" id="subClose" aria-label="Close">✕</button>
    </div>
    <form class="m-body" id="subForm">
      <label class="field">Title<input name="title" required placeholder="e.g. Linear"></label>
      <label class="field">URL (HTTPS)<input name="url" type="url" required placeholder="https://linear.app/"></label>
      <div class="field-err" id="subErr" hidden></div>
      <label class="field">Category<input name="cat" required placeholder="e.g. Productivity"></label>
      <label class="field">Description<textarea name="desc" rows="2" required placeholder="Concise one-sentence description."></textarea></label>
      <div style="display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap">
        <button type="button" class="npill" id="subCopyMd">Copy Markdown</button>
        <button type="submit" class="cta">Open GitHub Issue ↗</button>
      </div>
    </form>
  </dialog>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>

  <script>
    const PAGE_SIZE = 60;
    const SAVED_KEY = "onenomad-saved-v1";
    const IDB_NAME = "onenomad-db";
    const IDB_STORE = "prefs";
    const IDB_KEY = "saved-urls";
    const SVG_NS = "http://www.w3.org/2000/svg";
    const GLOW = ["#0F766E","#0284C7","#4F46E5","#B45309","#BE123C","#2F5D46","#0369A1","#334155"];
    const COLLECTIONS = [
      { title: "AI Coding & Agents", desc: "Top coding assistants, local LLM runtimes, and orchestration tools.", match: x => x.c === "Artificial Intelligence" },
      { title: "Self-Hosted & Open Source", desc: "Own your stack with free, privacy-first alternatives to SaaS.", match: x => x.c === "Open Source" },
      { title: "Privacy & Security Toolkit", desc: "VPNs, encrypted tools, OSINT, and data-broker removal.", match: x => x.c === "Privacy" },
      { title: "Points, Cards & Deals", desc: "Credit card optimization, deal trackers, and buyer clubs.", match: x => ["Credit Cards","Discounts and Deals","Buyer Clubs"].includes(x.c) },
      { title: "Indie Maker & Dev Stack", desc: "Editors, cloud backends, UI kits, and developer essentials.", match: x => x.c === "App and Web Development" },
      { title: "Travel Smart", desc: "Flight alerts, rail routes, lounges, and live trackers.", match: x => ["Travel","Aviation and Vessel Tracker","Navigation and Maps"].includes(x.c) },
    ];

    let allItems = [], diverseItems = [], topics = [], filtered = [], shown = PAGE_SIZE;
    let viewTab = "directory", activeTopic = "", activeCat = "", activeSub = "", activeSort = "diverse", activeQ = "";
    let savedSet = new Set(), curIdx = 0, curTab = "overview", cmdSel = 0, cmdResults = [];
    try { const r = JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"); if (Array.isArray(r)) savedSet = new Set(r); } catch (_) {}

    const meta = document.querySelector('meta[name="color-scheme"]');
    const mq = matchMedia("(prefers-color-scheme: dark)");
    const reducedMotionMQ = matchMedia("(prefers-reduced-motion: reduce)");

    function withViewTransition(fn) {
      if (document.startViewTransition && !reducedMotionMQ.matches) {
        return document.startViewTransition(fn);
      }
      fn();
      return null;
    }

    document.getElementById("themeBtn").addEventListener("click", () => {
      const dark = meta.content === "dark" || (meta.content === "light dark" && mq.matches);
      const target = dark ? "light" : "dark";
      meta.content = target;
      try { localStorage.setItem("color-scheme", target); } catch (_) {}
      toast(target === "dark" ? "Dark mode" : "Light mode");
    });

    const toastEl = document.getElementById("toast");
    let toastT;
    function toast(m, actionLabel, onAction) {
      toastEl.replaceChildren();
      const span = document.createElement("span");
      span.textContent = m;
      toastEl.appendChild(span);
      if (actionLabel && typeof onAction === "function") {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = actionLabel;
        b.onclick = () => { toastEl.classList.remove("show"); onAction(); };
        toastEl.appendChild(b);
      }
      toastEl.classList.add("show");
      clearTimeout(toastT);
      if (!actionLabel) toastT = setTimeout(() => toastEl.classList.remove("show"), 1800);
    }

    const colorOf = (s) => GLOW[[...s].reduce((a, c) => a + c.charCodeAt(0), 0) % GLOW.length];

    // IndexedDB Bookmark Sync (mirrors savedSet with localStorage fallback)
    function openIdb() {
      return new Promise((resolve, reject) => {
        if (!("indexedDB" in window)) return reject(new Error("no-idb"));
        const req = indexedDB.open(IDB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(IDB_STORE)) db.createObjectStore(IDB_STORE);
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    }
    async function idbWriteSaved(list) {
      try {
        const db = await openIdb();
        const tx = db.transaction(IDB_STORE, "readwrite");
        tx.objectStore(IDB_STORE).put(list, IDB_KEY);
      } catch (_) {}
    }
    async function idbReadSaved() {
      try {
        const db = await openIdb();
        return await new Promise((resolve) => {
          const tx = db.transaction(IDB_STORE, "readonly");
          const req = tx.objectStore(IDB_STORE).get(IDB_KEY);
          req.onsuccess = () => resolve(Array.isArray(req.result) ? req.result : null);
          req.onerror = () => resolve(null);
        });
      } catch (_) {
        return null;
      }
    }

    const savePersist = () => {
      const list = [...savedSet];
      try { localStorage.setItem(SAVED_KEY, JSON.stringify(list)); } catch (_) {}
      idbWriteSaved(list);
      document.getElementById("savedNav").textContent = `Saved (${savedSet.size})`;
    };

    // Crisp color-tinted SVG monogram badge (zero external requests, instant LCP, offline-ready)
    function makeFav(it, size = 38) {
      const d = document.createElement("div");
      d.className = "fav";
      d.style.width = d.style.height = `${size}px`;
      const baseColor = colorOf(it.h || it.c || it.t || "?");
      d.style.background = `color-mix(in srgb, ${baseColor} 14%, var(--bg))`;
      d.style.borderColor = `color-mix(in srgb, ${baseColor} 28%, var(--line))`;
      d.style.color = baseColor;

      const label = (it.t || it.h || "?").replace(/[^A-Za-z0-9]/g, "").slice(0, 2).toUpperCase() || "?";
      const svg = document.createElementNS(SVG_NS, "svg");
      svg.setAttribute("viewBox", "0 0 38 38");
      svg.setAttribute("aria-hidden", "true");
      const txt = document.createElementNS(SVG_NS, "text");
      txt.setAttribute("x", "19");
      txt.setAttribute("y", "19");
      txt.setAttribute("text-anchor", "middle");
      txt.setAttribute("dominant-baseline", "central");
      txt.setAttribute("fill", "currentColor");
      txt.setAttribute("font-family", "Inter, -apple-system, BlinkMacSystemFont, sans-serif");
      txt.setAttribute("font-weight", "700");
      txt.setAttribute("font-size", label.length > 1 ? "13" : "15");
      txt.setAttribute("letter-spacing", "-0.03em");
      txt.textContent = label;
      svg.appendChild(txt);
      d.appendChild(svg);
      return d;
    }

    function roundRobin(items) {
      const b = new Map();
      items.forEach(x => { if (!b.has(x.c)) b.set(x.c, []); b.get(x.c).push(x); });
      const qs = [...b.values()], out = []; let i = 0;
      while (out.length < items.length) {
        let any = false;
        for (const q of qs) { if (i < q.length) { out.push(q[i]); any = true; } }
        if (!any) break; i++;
      }
      return out;
    }

    function syncURL() {
      const p = new URLSearchParams();
      if (activeQ) p.set("q", activeQ);
      if (activeTopic) p.set("topic", activeTopic);
      if (activeCat) p.set("cat", activeCat);
      if (activeSub) p.set("sub", activeSub);
      if (activeSort !== "diverse") p.set("sort", activeSort);
      if (viewTab === "saved") p.set("view", "saved");
      else if (viewTab === "collections") p.set("view", "collections");
      const qs = p.toString();
      history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
    }

    function readURL() {
      const p = new URLSearchParams(location.search);
      if (p.get("q")) { activeQ = p.get("q"); document.getElementById("heroQ").value = activeQ; }
      if (p.get("topic")) activeTopic = p.get("topic");
      if (p.get("cat")) activeCat = p.get("cat");
      if (p.get("sub")) activeSub = p.get("sub");
      if (p.get("sort")) { activeSort = p.get("sort"); document.getElementById("sortSelect").value = activeSort; }
      if (p.get("view") === "saved" || p.get("view") === "collections") viewTab = p.get("view");
    }

    function renderTopics() {
      const counts = new Map();
      allItems.forEach(x => counts.set(x.tp, (counts.get(x.tp) || 0) + 1));
      const el = document.getElementById("topicPills"); el.replaceChildren(); jump.replaceChildren();
      [["", allItems.length], ...topics.map(t => [t, counts.get(t) || 0])].forEach(([tp, cnt]) => {
        const b = document.createElement("button"); b.type = "button";
        b.className = "cpill" + (tp === activeTopic ? " active" : "");
        const n = document.createElement("span"); n.textContent = tp || "All";
        const c = document.createElement("span"); c.className = "cnt"; c.textContent = cnt.toLocaleString();
        b.append(n, c);
        b.onclick = () => withViewTransition(() => {
          activeTopic = tp; activeCat = ""; activeSub = "";
          renderTopics(); populateCats(); populateSubs(); apply();
        });
        const selected = b.classList.contains("active");
        b.setAttribute("aria-pressed", String(selected));
        jump.add(new Option(n.textContent + " (" + c.textContent + ")", n.textContent, false, selected));
        el.appendChild(b);
      });
    }

    function populateCats() {
      const pool = activeTopic ? allItems.filter(x => x.tp === activeTopic) : allItems;
      const cats = [...new Set(pool.map(x => x.c))].sort();
      const sel = document.getElementById("catSelect"); sel.replaceChildren();
      const o0 = document.createElement("option"); o0.value = ""; o0.textContent = `All categories (${cats.length})`; sel.appendChild(o0);
      cats.forEach(c => { const o = document.createElement("option"); o.value = c; o.textContent = c; sel.appendChild(o); });
      if (!cats.includes(activeCat)) activeCat = "";
      sel.value = activeCat;
    }

    function populateSubs() {
      const wrap = document.getElementById("subWrap"), sel = document.getElementById("subSelect");
      if (!activeCat) { wrap.hidden = true; activeSub = ""; return; }
      const subs = [...new Set(allItems.filter(x => x.c === activeCat && x.s).map(x => x.s))].sort();
      if (subs.length <= 1) { wrap.hidden = true; activeSub = ""; return; }
      sel.replaceChildren();
      const o0 = document.createElement("option"); o0.value = ""; o0.textContent = `All (${subs.length})`; sel.appendChild(o0);
      subs.forEach(s => { const o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o); });
      if (!subs.includes(activeSub)) activeSub = "";
      sel.value = activeSub; wrap.hidden = false;
    }

    function renderCollections() {
      const el = document.getElementById("colGrid"); el.replaceChildren();
      COLLECTIONS.forEach(col => {
        const cnt = allItems.filter(col.match).length;
        const b = document.createElement("button"); b.type = "button"; b.className = "col-card";
        const c = document.createElement("span"); c.className = "col-count"; c.textContent = `${cnt} ENTRIES`;
        const h = document.createElement("h3"); h.textContent = col.title;
        const p = document.createElement("p"); p.textContent = col.desc;
        b.append(c, h, p);
        b.onclick = () => withViewTransition(() => {
          viewTab = "directory";
          document.querySelectorAll("[data-view-tab]").forEach(btn => btn.classList.toggle("active", btn.dataset.viewTab === "directory"));
          document.getElementById("collectionsSec").hidden = true;
          document.getElementById("dirWrap").hidden = false;
          document.getElementById("heroSec").hidden = false;
          if (col.title === "AI Coding & Agents") { activeCat = "Artificial Intelligence"; activeTopic = ""; }
          else if (col.title === "Self-Hosted & Open Source") { activeCat = "Open Source"; activeTopic = ""; }
          else if (col.title === "Privacy & Security Toolkit") { activeCat = "Privacy"; activeTopic = ""; }
          else if (col.title === "Indie Maker & Dev Stack") { activeCat = "App and Web Development"; activeTopic = ""; }
          else if (col.title === "Travel Smart") { activeTopic = "Travel, Transit & Weather"; activeCat = ""; }
          else { activeTopic = "Money, Business & Careers"; activeCat = ""; }
          activeSub = ""; renderTopics(); populateCats(); populateSubs(); apply();
        });
        el.appendChild(b);
      });
    }

    const jump = document.getElementById("jump");
    const rail = document.querySelector(".pills");
    jump.onchange = () => rail.children[jump.selectedIndex].click();

    const pinKey = location.pathname + ":searches";
    const pinButton = document.getElementById("pinSearch");
    const shareButton = document.getElementById("shareView");
    const shuffle = document.getElementById("shuffle");
    let pins = [];
    try {
      const stored = JSON.parse(localStorage.getItem(pinKey));
      if (Array.isArray(stored)) pins = stored.filter(x => typeof x === "string" && x.startsWith("?"));
    } catch {}

    function updateTools() {
      const query = location.search;
      const saved = viewTab === "saved";
      shareButton.hidden = saved;
      pinButton.hidden = saved || !query || pins.includes(query);
      shuffle.hidden = filtered.length < 2;
      const list = document.getElementById("pins");
      list.replaceChildren();
      for (const search of pins) {
        const chip = document.createElement("span");
        chip.className = "pin";
        const link = document.createElement("a");
        link.href = search;
        link.textContent = [...new URLSearchParams(search).values()].join(" · ");
        const remove = document.createElement("button");
        remove.textContent = "×";
        remove.setAttribute("aria-label", "Forget search " + link.textContent);
        remove.onclick = () => storePins(pins.filter(x => x !== search));
        chip.append(link, remove);
        list.append(chip);
      }
    }

    function storePins(next) {
      try {
        localStorage.setItem(pinKey, JSON.stringify(next));
        pins = next;
        updateTools();
      } catch { toast("Browser storage unavailable"); }
    }
    pinButton.onclick = () => storePins([...pins, location.search]);
    shareButton.onclick = async () => {
      try {
        await navigator.clipboard.writeText(location.href);
        toast("View link copied");
      } catch { toast("Copy the address from your browser"); }
    };
    shuffle.onclick = () => {
      for (let i = filtered.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [filtered[i], filtered[j]] = [filtered[j], filtered[i]];
      }
      render(true);
      toast("Shuffled this view once");
    };

    function apply() {
      const terms = activeQ.toLowerCase().trim().split(/\s+/).filter(Boolean);
      const base = activeSort === "diverse" ? diverseItems : allItems;
      filtered = base.filter(x => {
        if (viewTab === "saved" && !savedSet.has(x.u)) return false;
        if (activeTopic && x.tp !== activeTopic) return false;
        if (activeCat && x.c !== activeCat) return false;
        if (activeSub && x.s !== activeSub) return false;
        if (!terms.length) return true;
        const h = `${x.t} ${x.d} ${x.c} ${x.s} ${x.h} ${x.tp}`.toLowerCase();
        return terms.every(t => h.includes(t));
      });
      if (activeSort === "az") filtered.sort((a, b) => a.t.localeCompare(b.t));
      else if (activeSort === "za") filtered.sort((a, b) => b.t.localeCompare(a.t));
      else if (activeSort === "cat") filtered.sort((a, b) => a.c.localeCompare(b.c) || a.t.localeCompare(b.t));
      document.getElementById("clearQ").hidden = !activeQ;
      syncURL();
      render(true);
    }

    function render(reset = false) {
      updateTools();
      if (reset) shown = PAGE_SIZE;
      const slice = filtered.slice(0, shown);
      const grid = document.getElementById("grid"); grid.replaceChildren();
      if (!slice.length) {
        const div = document.createElement("div"); div.className = "empty";
        div.textContent = viewTab === "saved" && !savedSet.size
          ? "No saved links yet. Select ☆ to save it."
          : "No matching entries. Try a broader query or reset filters.";
        grid.appendChild(div);
      } else {
        const frag = document.createDocumentFragment();
        slice.forEach((it, idx) => {
          const card = document.createElement("article");
          const isS = savedSet.has(it.u);
          card.className = "card" + (isS ? " is-saved" : "");
          card.tabIndex = 0;
          card.setAttribute("role", "button");
          card.setAttribute("aria-label", `${it.t} — ${it.c}`);
          const glow = document.createElement("div"); glow.className = "card-glow";
          glow.style.background = `radial-gradient(circle at 88% 12%, ${colorOf(it.c)}, transparent 62%)`;
          const head = document.createElement("div"); head.className = "card-head";
          head.appendChild(makeFav(it));
          const acts = document.createElement("div"); acts.className = "card-actions";
          const sb = document.createElement("button"); sb.type = "button";
          sb.className = "fab" + (isS ? " saved" : ""); sb.title = isS ? "Remove bookmark" : "Save"; sb.textContent = isS ? "★" : "☆";
          sb.onclick = e => {
            e.stopPropagation();
            if (savedSet.has(it.u)) { savedSet.delete(it.u); toast("Removed"); } else { savedSet.add(it.u); toast("Saved"); }
            savePersist();
            if (viewTab === "saved") apply();
            else {
              const n = savedSet.has(it.u);
              card.classList.toggle("is-saved", n);
              sb.className = "fab" + (n ? " saved" : "");
              sb.textContent = n ? "★" : "☆";
            }
          };
          const cb = document.createElement("button"); cb.type = "button"; cb.className = "fab"; cb.title = "Copy URL"; cb.textContent = "⧉";
          cb.onclick = async e => { e.stopPropagation(); try { await navigator.clipboard.writeText(it.u); toast("Copied link"); } catch (_) { toast(it.h); } };
          const vb = document.createElement("a"); vb.className = "fab"; vb.href = it.u; vb.target = "_blank"; vb.rel = "noopener noreferrer"; vb.title = "Visit site"; vb.textContent = "↗";
          vb.onclick = e => e.stopPropagation();
          acts.append(sb, cb, vb); head.appendChild(acts);

          const body = document.createElement("div"); body.className = "card-body";
          const h3 = document.createElement("h3"); h3.className = "card-title"; h3.textContent = it.t;
          const p = document.createElement("p"); p.className = "card-desc"; p.textContent = it.d;
          body.append(h3, p);

          const metaEl = document.createElement("div"); metaEl.className = "card-meta";
          const tag = document.createElement("span"); tag.className = "pill-tag"; tag.textContent = it.c;
          const dom = document.createElement("span"); dom.className = "domain"; dom.textContent = it.h;
          metaEl.append(tag, dom);

          card.append(glow, head, body, metaEl);
          card.onclick = () => openDetail(idx);
          card.onkeydown = e => { if (e.target !== card) return; if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openDetail(idx); } };
          frag.appendChild(card);
        });
        grid.appendChild(frag);
      }
      document.getElementById("countTxt").textContent = `${filtered.length.toLocaleString()} ${filtered.length === 1 ? "entry" : "entries"}`;
      document.getElementById("moreBtn").hidden = shown >= filtered.length;
      const hasF = Boolean(activeQ || activeTopic || activeCat || activeSub || activeSort !== "diverse");
      document.getElementById("resetBtn").hidden = !hasF;
      const savedTools = document.getElementById("savedTools");
      savedTools.hidden = viewTab !== "saved";
      document.getElementById("exportSavedBtn").hidden = !(viewTab === "saved" && savedSet.size > 0);
      document.getElementById("exportJsonBtn").hidden = !(viewTab === "saved" && savedSet.size > 0);
    }

    function openDetail(idx) {
      if (!filtered.length) return;
      curIdx = (idx + filtered.length) % filtered.length;
      const it = filtered[curIdx];
      document.getElementById("dVisit").href = it.u;
      const ds = document.getElementById("dSave");
      ds.textContent = savedSet.has(it.u) ? "Saved ★" : "Save ☆";
      ds.onclick = () => {
        if (savedSet.has(it.u)) savedSet.delete(it.u); else savedSet.add(it.u);
        savePersist(); openDetail(curIdx); render(false);
      };
      document.getElementById("dShare").onclick = async () => {
        if (navigator.share) {
          try { await navigator.share({ title: it.t, text: it.d || it.c, url: it.u }); return; } catch (_) {}
        }
        try { await navigator.clipboard.writeText(it.u); toast("Copied link to share"); } catch (_) { toast(it.h); }
      };
      renderTab(it);
      const dm = document.getElementById("detailModal");
      if (!dm.open) dm.showModal();
    }

    function renderTab(it) {
      const el = document.getElementById("tabContent"); el.replaceChildren();
      if (curTab === "overview") {
        const top = document.createElement("div"); top.style.cssText = "display:flex;align-items:center;gap:14px;margin-bottom:14px";
        top.appendChild(makeFav(it, 48));
        const tx = document.createElement("div");
        const h = document.createElement("h2"); h.id = "dTitle"; h.style.cssText = "margin:0;font-size:22px;letter-spacing:-.02em"; h.textContent = it.t;
        const dm = document.createElement("div"); dm.className = "domain"; dm.textContent = it.h;
        tx.append(h, dm); top.appendChild(tx);
        const p = document.createElement("p"); p.style.cssText = "color:var(--muted);font-size:15px;margin:0;text-wrap:pretty"; p.textContent = it.d;
        const kv = document.createElement("div"); kv.className = "kv";
        [["TOPIC", it.tp], ["CATEGORY", it.c], ["SUBSECTION", it.s || "—"], ["DOMAIN", it.h]].forEach(([k, v]) => {
          const c = document.createElement("div"); c.className = "kv-cell";
          const s = document.createElement("span"); s.textContent = k;
          const st = document.createElement("strong"); st.textContent = v;
          c.append(s, st); kv.appendChild(c);
        });
        el.append(top, p, kv);
      } else {
        const raw = curTab === "md" ? `- [${it.t}](${it.u}) — ${it.d}` : JSON.stringify(it, null, 2);
        const pre = document.createElement("pre"); pre.className = "m-pre"; pre.textContent = raw;
        const cb = document.createElement("button"); cb.type = "button"; cb.className = "cta"; cb.textContent = `Copy ${curTab.toUpperCase()}`;
        cb.onclick = async () => { try { await navigator.clipboard.writeText(raw); toast(`Copied ${curTab.toUpperCase()}`); } catch (_) {} };
        el.append(pre, cb);
      }
    }

    function setTab(t) {
      withViewTransition(() => {
        viewTab = t;
        document.querySelectorAll("[data-view-tab]").forEach(b => b.classList.toggle("active", b.dataset.viewTab === t));
        document.getElementById("collectionsSec").hidden = t !== "collections";
        document.getElementById("dirWrap").hidden = t === "collections";
        document.getElementById("heroSec").hidden = t === "collections";
        if (t !== "collections") apply();
        else syncURL();
      });
    }

    function openCmd() {
      const m = document.getElementById("cmdModal");
      document.getElementById("cmdInput").value = "";
      document.getElementById("cmdAiOut").hidden = true;
      renderCmd(""); m.showModal();
      document.getElementById("cmdInput").focus();
    }
    function renderCmd(val) {
      const t = val.toLowerCase().trim();
      cmdResults = allItems.filter(x => !t || `${x.t} ${x.c} ${x.h} ${x.d}`.toLowerCase().includes(t)).slice(0, 24);
      cmdSel = 0; drawCmd();
    }
    function drawCmd() {
      const list = document.getElementById("cmdList"); list.replaceChildren();
      cmdResults.forEach((it, i) => {
        const b = document.createElement("button"); b.type = "button"; b.className = "cmd-item" + (i === cmdSel ? " sel" : "");
        b.appendChild(makeFav(it, 30));
        const tx = document.createElement("div"); tx.style.minWidth = "0";
        const nm = document.createElement("div"); nm.style.cssText = "font-weight:600;font-size:13.5px"; nm.textContent = it.t;
        const sb = document.createElement("div"); sb.style.cssText = "font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis"; sb.textContent = `${it.c} · ${it.h}`;
        tx.append(nm, sb); b.appendChild(tx);
        b.onclick = () => { document.getElementById("cmdModal").close(); window.open(it.u, "_blank", "noopener,noreferrer"); };
        list.appendChild(b);
      });
    }

    // Built-in Browser AI Hook (hidden when LanguageModel is unsupported)
    if ("LanguageModel" in window) {
      const aiBtn = document.getElementById("cmdAiBtn");
      const aiOut = document.getElementById("cmdAiOut");
      aiBtn.hidden = false;
      aiBtn.onclick = async () => {
        const q = document.getElementById("cmdInput").value.trim() || "What are the best picks here?";
        const ctx = cmdResults.slice(0, 12).map(x => `- ${x.t} (${x.c}): ${x.d}`).join("\n");
        aiOut.hidden = false;
        aiOut.textContent = "Thinking locally…";
        try {
          const session = await window.LanguageModel.create();
          const ans = await session.prompt(`Using only these One Nomad directory entries, concisely answer: "${q}"\n\n${ctx}`);
          aiOut.textContent = String(ans || "No answer generated.");
          if (typeof session.destroy === "function") session.destroy();
        } catch (err) {
          aiOut.textContent = "On-device AI unavailable right now.";
        }
      };
    }

    // WebMCP Adapter (4 read-only JSON-Schema tools)
    const webMcpTools = [
      {
        name: "search_items",
        description: "Search One Nomad curated directory items by text query.",
        inputSchema: {
          type: "object",
          properties: {
            query: { type: "string", description: "Keywords to match against title, description, category, or domain." },
            limit: { type: "number", description: "Maximum results to return (default 10)." }
          },
          required: ["query"]
        },
        execute: async ({ query = "", limit = 10 } = {}) => {
          const terms = String(query).toLowerCase().trim().split(/\s+/).filter(Boolean);
          const max = Math.min(Math.max(Number(limit) || 10, 1), 50);
          return allItems.filter(x => {
            const h = `${x.t} ${x.d} ${x.c} ${x.s} ${x.h} ${x.tp}`.toLowerCase();
            return terms.every(t => h.includes(t));
          }).slice(0, max);
        }
      },
      {
        name: "filter_category",
        description: "List One Nomad items belonging to a specific category name.",
        inputSchema: {
          type: "object",
          properties: {
            category: { type: "string", description: "Exact or partial category name." },
            limit: { type: "number", description: "Maximum results to return (default 20)." }
          },
          required: ["category"]
        },
        execute: async ({ category = "", limit = 20 } = {}) => {
          const q = String(category).toLowerCase().trim();
          const max = Math.min(Math.max(Number(limit) || 20, 1), 100);
          return allItems.filter(x => x.c.toLowerCase().includes(q)).slice(0, max);
        }
      },
      {
        name: "get_saved_items",
        description: "Return all items currently bookmarked by the user in One Nomad.",
        inputSchema: { type: "object", properties: {} },
        execute: async () => allItems.filter(x => savedSet.has(x.u))
      },
      {
        name: "get_random_item",
        description: "Return a random curated entry from the current filtered list or full directory.",
        inputSchema: { type: "object", properties: {} },
        execute: async () => {
          const pool = filtered.length ? filtered : allItems;
          return pool.length ? pool[Math.floor(Math.random() * pool.length)] : null;
        }
      }
    ];
    window.__ONENOMAD_TOOLS__ = webMcpTools;
    try {
      const ctx = document.modelContext || navigator.modelContext;
      if (ctx && typeof ctx.registerTool === "function") {
        webMcpTools.forEach(tool => {
          try { ctx.registerTool(tool); } catch (_) {}
        });
      }
    } catch (_) {}

    document.querySelectorAll("[data-view-tab]").forEach(b => b.onclick = () => setTab(b.dataset.viewTab));
    document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => {
      curTab = b.dataset.tab;
      document.querySelectorAll("[data-tab]").forEach(x => x.classList.toggle("active", x === b));
      renderTab(filtered[curIdx]);
    });
    document.querySelectorAll(".sug").forEach(b => b.onclick = () => {
      activeQ = b.dataset.q; document.getElementById("heroQ").value = activeQ; apply();
    });
    document.getElementById("heroForm").onsubmit = e => { e.preventDefault(); activeQ = document.getElementById("heroQ").value; apply(); };
    document.getElementById("heroQ").oninput = e => { activeQ = e.target.value; apply(); };
    document.getElementById("clearQ").onclick = () => { activeQ = ""; document.getElementById("heroQ").value = ""; apply(); };
    document.getElementById("catSelect").onchange = e => withViewTransition(() => { activeCat = e.target.value; activeSub = ""; populateSubs(); apply(); });
    document.getElementById("subSelect").onchange = e => withViewTransition(() => { activeSub = e.target.value; apply(); });
    document.getElementById("sortSelect").onchange = e => withViewTransition(() => { activeSort = e.target.value; apply(); });
    document.getElementById("refineBtn").onclick = () => { const p = document.getElementById("refinePanel"); p.hidden = !p.hidden; document.getElementById("refineBtn").setAttribute("aria-expanded", String(!p.hidden)); };
    document.getElementById("moreBtn").onclick = () => { shown += PAGE_SIZE; render(false); };
    document.getElementById("resetBtn").onclick = () => withViewTransition(() => {
      activeQ = ""; activeTopic = ""; activeCat = ""; activeSub = ""; activeSort = "diverse";
      document.getElementById("heroQ").value = ""; document.getElementById("sortSelect").value = "diverse";
      renderTopics(); populateCats(); populateSubs(); apply();
    });

    // Saved tab export / import actions
    document.getElementById("exportSavedBtn").onclick = async () => {
      const md = allItems.filter(x => savedSet.has(x.u)).map(x => `- [${x.t}](${x.u}) — ${x.d}`).join("\n");
      try { await navigator.clipboard.writeText(md); toast(`Copied ${savedSet.size} links as Markdown`); } catch (_) {}
    };
    document.getElementById("exportJsonBtn").onclick = () => {
      const data = JSON.stringify({ version: 1, exportedAt: new Date().toISOString(), urls: [...savedSet] }, null, 2);
      const blob = new Blob([data], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "onenomad-saved.json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      toast(`Exported ${savedSet.size} bookmarks`);
    };
    document.getElementById("importJsonBtn").onclick = () => document.getElementById("importJsonInput").click();
    document.getElementById("importJsonInput").onchange = async (e) => {
      const file = e.target.files && e.target.files[0];
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        const urls = Array.isArray(parsed) ? parsed : (Array.isArray(parsed.urls) ? parsed.urls : []);
        let added = 0;
        urls.forEach(u => {
          if (typeof u === "string" && u.startsWith("https://") && !savedSet.has(u)) {
            savedSet.add(u);
            added++;
          }
        });
        savePersist();
        apply();
        toast(`Imported ${added} new ${added === 1 ? "bookmark" : "bookmarks"}`);
      } catch (_) {
        toast("Invalid JSON file");
      } finally {
        e.target.value = "";
      }
    };

    const setDens = (mode) => withViewTransition(() => {
      const g = document.getElementById("grid");
      g.classList.toggle("cols2", mode === "2");
      g.classList.toggle("list-view", mode === "list");
      document.getElementById("colCards").classList.toggle("active", mode !== "list");
      ["col2","col3","colList"].forEach(id => document.getElementById(id).classList.remove("active"));
      document.getElementById(mode === "2" ? "col2" : mode === "list" ? "colList" : "col3").classList.add("active");
    });
    document.getElementById("colCards").onclick = () => setDens("3");
    document.getElementById("col2").onclick = () => setDens("2");
    document.getElementById("col3").onclick = () => setDens("3");
    document.getElementById("colList").onclick = () => setDens("list");
    document.getElementById("prevBtn").onclick = () => openDetail(curIdx - 1);
    document.getElementById("nextBtn").onclick = () => openDetail(curIdx + 1);
    document.getElementById("dClose").onclick = () => document.getElementById("detailModal").close();
    document.getElementById("detailModal").onclick = e => { if (e.target.id === "detailModal") e.target.close(); };
    document.getElementById("surpriseBtn").onclick = () => openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
    document.getElementById("cmdBtn").onclick = openCmd;
    document.getElementById("mobileCmd").onclick = openCmd;
    document.getElementById("cmdModal").onclick = e => { if (e.target.id === "cmdModal") e.target.close(); };
    document.getElementById("cmdInput").oninput = e => renderCmd(e.target.value);
    document.getElementById("cmdInput").onkeydown = e => {
      if (e.key === "ArrowDown") { e.preventDefault(); cmdSel = Math.min(cmdSel + 1, cmdResults.length - 1); drawCmd(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); cmdSel = Math.max(cmdSel - 1, 0); drawCmd(); }
      else if (e.key === "Enter" && cmdResults[cmdSel]) { e.preventDefault(); document.getElementById("cmdModal").close(); window.open(cmdResults[cmdSel].u, "_blank", "noopener,noreferrer"); }
    };

    // Submit modal with duplicate checking
    const subM = document.getElementById("submitModal"), subErr = document.getElementById("subErr");
    document.getElementById("submitNavBtn").onclick = () => { subErr.hidden = true; subM.showModal(); };
    document.getElementById("subClose").onclick = () => subM.close();
    subM.onclick = e => { if (e.target === subM) subM.close(); };
    function validateSub(fd) {
      const url = (fd.get("url") || "").trim();
      if (!url.startsWith("https://")) return "URL must start with https://";
      const norm = url.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase();
      const dup = allItems.find(x => x.u.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase() === norm);
      if (dup) return `Already listed in ${dup.c}: ${dup.t}`;
      return "";
    }
    document.getElementById("subCopyMd").onclick = async () => {
      const fd = new FormData(document.getElementById("subForm"));
      const err = validateSub(fd);
      if (err) { subErr.textContent = err; subErr.hidden = false; return; }
      subErr.hidden = true;
      const rawDesc = String(fd.get("desc") || "").trim();
      const desc = rawDesc && !/[.!?]$/.test(rawDesc) ? rawDesc + "." : rawDesc;
      const md = `- [${String(fd.get("title") || "").trim()}](${String(fd.get("url") || "").trim()}) — ${desc}`;
      try { await navigator.clipboard.writeText(md); toast("Copied Markdown entry"); } catch (_) {}
    };
    document.getElementById("subForm").onsubmit = e => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const err = validateSub(fd);
      if (err) { subErr.textContent = err; subErr.hidden = false; return; }
      const rawTitle = String(fd.get("title") || "").trim();
      const rawUrl = String(fd.get("url") || "").trim();
      const rawCat = String(fd.get("cat") || "").trim();
      const rawDesc = String(fd.get("desc") || "").trim();
      const desc = rawDesc && !/[.!?]$/.test(rawDesc) ? rawDesc + "." : rawDesc;
      const title = encodeURIComponent(`[Add] ${rawTitle}`);
      const body = encodeURIComponent(`### Title\n\n${rawTitle}\n\n### HTTPS URL\n\n${rawUrl}\n\n### Category\n\n${rawCat}\n\n### One-line Description\n\n${desc}\n\n### Duplicate Check\n\n- [x] I searched One Nomad and confirmed this URL is not already listed.`);
      window.open(`https://github.com/aamirmanisa/onenomad/issues/new?template=suggest-link.yml&labels=submission&title=${title}&body=${body}`, "_blank", "noopener,noreferrer");
      subM.close();
    };

    // Global keyboard shortcuts
    document.addEventListener("keydown", e => {
      const tag = document.activeElement ? document.activeElement.tagName : "";
      const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(tag);
      const detailOpen = document.getElementById("detailModal").open;
      const anyDialog = Boolean(document.querySelector("dialog[open]"));

      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openCmd();
      } else if (detailOpen && e.key === "ArrowLeft") {
        e.preventDefault();
        openDetail(curIdx - 1);
      } else if (detailOpen && e.key === "ArrowRight") {
        e.preventDefault();
        openDetail(curIdx + 1);
      } else if (!typing && !anyDialog && e.key === "/") {
        e.preventDefault();
        document.getElementById("heroQ").focus();
      } else if (!typing && !anyDialog && e.key.toLowerCase() === "r" && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault();
        openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
      } else if (!typing && !anyDialog && e.key === "?") {
        e.preventDefault();
        const pop = document.getElementById("shortcutsPop");
        if (pop && typeof pop.togglePopover === "function") pop.togglePopover();
      }
    });

    // Hydrate IndexedDB bookmarks, then load data.json
    idbReadSaved().then(idbList => {
      if (idbList && idbList.length) {
        let changed = false;
        idbList.forEach(u => { if (typeof u === "string" && !savedSet.has(u)) { savedSet.add(u); changed = true; } });
        if (changed) {
          document.getElementById("savedNav").textContent = `Saved (${savedSet.size})`;
          if (viewTab === "saved" && allItems.length) apply();
        }
      }
    });

    fetch("data.json").then(r => r.json()).then(data => {
      topics = data.topics; allItems = data.items; diverseItems = roundRobin(allItems);
      const cats = new Set(allItems.map(x => x.c)).size;
      document.getElementById("heroSub").textContent = `${allItems.length.toLocaleString()} handpicked links across ${cats} categories.`;
      savePersist(); readURL(); renderTopics(); populateCats(); populateSubs(); renderCollections();
      setTab(viewTab);
    }).catch(() => { document.getElementById("heroSub").textContent = "Failed to load directory data."; });

    // Service Worker registration with update-available toast
    if ("serviceWorker" in navigator) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("sw.js").then((reg) => {
          const promptUpdate = (worker) => {
            if (!worker) return;
            toast("Update available", "Reload", () => {
              worker.postMessage({ type: "SKIP_WAITING" });
            });
          };
          if (reg.waiting) promptUpdate(reg.waiting);
          reg.addEventListener("updatefound", () => {
            const nw = reg.installing;
            if (!nw) return;
            nw.addEventListener("statechange", () => {
              if (nw.state === "installed" && navigator.serviceWorker.controller) {
                promptUpdate(nw);
              }
            });
          });
          let refreshing = false;
          navigator.serviceWorker.addEventListener("controllerchange", () => {
            if (!refreshing) { refreshing = true; location.reload(); }
          });
        }).catch(() => {});
      });
    }
  </script>
</body>
</html>
"""


def main():
    css = (Path(ROOT) / "assets" / "directory.css").read_text(encoding="utf-8")
    topics, items, topic_files = parse_categories()
    assert len(items) > 3000, f"Unexpectedly few items: {len(items)}"
    assert all(x["u"].startswith("https://") for x in items), "Found non-HTTPS URL"

    cat_counts = Counter(x["c"] for x in items)
    topic_counts = Counter(x["tp"] for x in items)
    item_count = len(items)
    cat_count = len(cat_counts)

    data_json = json.dumps({"topics": topics, "items": items}, ensure_ascii=False, separators=(",", ":"))
    cache_ver = hashlib.sha256((data_json + HTML_TEMPLATE + css).encode("utf-8")).hexdigest()[:8]

    rendered_html = (
        HTML_TEMPLATE.replace("__DIRECTORY_CSS__", css)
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
