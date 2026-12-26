#!/usr/bin/env python3
"""Build a high-craft, searchable static directory site for One Nomad from categories/*.md."""
import glob
import json
import os
import re
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "site")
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
    for path in sorted(glob.glob(os.path.join(ROOT, "categories", "*.md"))):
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
                desc = re.sub(r"^[—–\-:]\s*", "", rest)
                desc = clean_md_inline(desc)
                host = urlparse(url).netloc.lower().removeprefix("www.")
                items.append({
                    "t": title,
                    "u": url,
                    "d": desc,
                    "tp": topic,
                    "c": h2,
                    "s": h3,
                    "h": host,
                })
    return topics, items


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#0F766E"/>
  <circle cx="32" cy="32" r="20" fill="none" stroke="#FFFFFF" stroke-width="2.5" opacity="0.5"/>
  <path d="M32 12 L37 32 L32 37 L27 32 Z" fill="#FFFFFF"/>
  <path d="M32 52 L37 32 L32 27 L27 32 Z" fill="#99F6E4"/>
</svg>"""


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    try {
      const saved = localStorage.getItem("color-scheme");
      if (saved === "light" || saved === "dark") {
        document.querySelector('meta[name="color-scheme"]').content = saved;
      }
    } catch (_) {}
  </script>
  <title>One Nomad — Curated Field Guide</title>
  <meta name="description" content="A curated, searchable field guide to 3,590+ websites, tools, apps, and brands across 93 categories.">
  <meta property="og:title" content="One Nomad — Curated Field Guide">
  <meta property="og:description" content="Instant search across 3,590+ curated websites, apps, tools, and brands.">
  <meta property="og:type" content="website">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#F6F5F0, #0A0F1C);
      --surface: light-dark(#FFFFFF, #111827);
      --surface-2: light-dark(#EFECE4, #172033);
      --ink: light-dark(#0F172A, #F1F5F9);
      --muted: light-dark(#475569, #94A3B8);
      --border: light-dark(#E2DFD5, #1E293B);
      --border-strong: light-dark(#CBD5E1, #334155);
      --accent: light-dark(#0F766E, #2DD4BF);
      --accent-soft: light-dark(#CCFBF1, rgba(45, 212, 191, 0.14));
      --accent-ink: light-dark(#FFFFFF, #042F2E);
      --save: light-dark(#BE123C, #FB7185);
      --save-soft: light-dark(#FFE4E6, rgba(251, 113, 133, 0.14));
      --display: "Space Grotesk", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --sans: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
      --ease: cubic-bezier(0.23, 1, 0.32, 1);
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }

    [hidden] { display: none !important; }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      font-family: var(--sans);
      background: var(--bg);
      color: var(--ink);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    .wrap { max-width: 1240px; margin: 0 auto; padding: 0 20px; }

    /* Top Header */
    header.site-header {
      padding: 28px 0 20px;
      border-bottom: 1px solid var(--border);
    }
    .header-row {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 20px;
      flex-wrap: wrap;
    }
    .brand { display: flex; align-items: center; gap: 14px; }
    .brand-icon {
      width: 44px;
      height: 44px;
      border-radius: 12px;
      flex: none;
    }
    h1 {
      margin: 0;
      font-family: var(--display);
      font-size: clamp(1.7rem, 3vw, 2.3rem);
      font-weight: 700;
      letter-spacing: -0.03em;
      line-height: 1.1;
    }
    .subtitle {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 0.94rem;
      max-width: 58ch;
    }
    .header-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .btn {
      font: inherit;
      font-size: 0.82rem;
      font-weight: 600;
      padding: 8px 13px;
      border-radius: 9999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
      transition: border-color 140ms var(--ease), color 140ms var(--ease), background 140ms var(--ease), transform 120ms var(--ease);
    }
    .btn:hover, .btn:focus-visible { border-color: var(--accent); color: var(--accent); outline: none; }
    .btn:active { transform: scale(0.97); }
    .btn[aria-pressed="true"] { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
    .btn-primary { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }
    .btn-primary:hover, .btn-primary:focus-visible { opacity: 0.92; color: var(--accent-ink); }
    .btn-ghost { background: transparent; border-color: transparent; color: var(--muted); padding: 6px 10px; }
    .btn-ghost:hover { color: var(--ink); background: var(--surface-2); border-color: transparent; }

    .metrics {
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
      margin-top: 16px;
      font-family: var(--mono);
      font-size: 0.76rem;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .metrics strong { color: var(--ink); font-weight: 600; }

    /* Spotlight / Topic Jump Cards */
    .spotlight {
      padding: 18px 0 4px;
    }
    .spotlight-label {
      font-family: var(--mono);
      font-size: 0.72rem;
      color: var(--muted);
      letter-spacing: 0.04em;
      margin: 0 0 10px;
    }
    .topic-strip {
      display: flex;
      gap: 8px;
      overflow-x: auto;
      scrollbar-width: none;
      padding-bottom: 6px;
    }
    .topic-strip::-webkit-scrollbar { display: none; }
    .topic-chip {
      flex: none;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 8px 14px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font: inherit;
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      transition: border-color 140ms var(--ease), background 140ms var(--ease), transform 120ms var(--ease);
    }
    .topic-chip:hover { border-color: var(--accent); transform: translateY(-1px); }
    .topic-chip[aria-pressed="true"] {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }
    .topic-chip .cnt {
      font-family: var(--mono);
      font-size: 0.72rem;
      color: var(--muted);
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }
    .topic-chip[aria-pressed="true"] .cnt { color: var(--accent); }

    /* Sticky Toolbar */
    .toolbar {
      position: sticky;
      top: 0;
      z-index: 20;
      background: color-mix(in srgb, var(--bg) 90%, transparent);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 12px 0;
      margin-top: 8px;
    }
    .toolbar-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto auto auto auto;
      gap: 8px;
      align-items: center;
    }
    .search-box { position: relative; display: flex; align-items: center; }
    .search-icon {
      position: absolute;
      left: 13px;
      width: 16px;
      height: 16px;
      color: var(--muted);
      pointer-events: none;
    }
    .search-box input {
      width: 100%;
      font: inherit;
      font-size: 0.92rem;
      padding: 10px 44px 10px 38px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
    }
    .search-box input:focus { outline: 2px solid var(--accent); outline-offset: -1px; border-color: transparent; }
    .kbd {
      position: absolute;
      right: 10px;
      font-family: var(--mono);
      font-size: 0.72rem;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 1px 6px;
      pointer-events: none;
    }
    select {
      font: inherit;
      font-size: 0.84rem;
      padding: 10px 10px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      max-width: 210px;
    }
    select:focus-visible { outline: 2px solid var(--accent); outline-offset: -1px; }
    .view-toggle {
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface);
      overflow: hidden;
    }
    .view-toggle button {
      font: inherit;
      font-size: 0.8rem;
      font-weight: 600;
      padding: 9px 11px;
      border: 0;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
    }
    .view-toggle button[aria-pressed="true"] {
      background: var(--accent-soft);
      color: var(--accent);
    }

    /* Main Content Layout */
    .meta-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      padding: 16px 0 12px;
      font-size: 0.84rem;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .meta-actions { display: flex; gap: 8px; align-items: center; }

    /* Cards Grid */
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 12px;
      padding-bottom: 24px;
    }
    .grid.list-view {
      grid-template-columns: 1fr;
      gap: 0;
      border: 1px solid var(--border);
      border-radius: 12px;
      background: var(--surface);
      overflow: hidden;
      margin-bottom: 24px;
      padding-bottom: 0;
    }

    article.card {
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 16px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      transition: border-color 140ms var(--ease), transform 140ms var(--ease);
    }
    article.card:hover { border-color: var(--accent); transform: translateY(-1px); }
    article.card:has(a.card-link:focus-visible) { outline: 2px solid var(--accent); outline-offset: 2px; }
    article.card a.card-link {
      color: inherit;
      text-decoration: none;
    }
    article.card a.card-link::after { content: ""; position: absolute; inset: 0; border-radius: 12px; }
    article.card a.card-link:focus-visible { outline: none; }
    article.card button { position: relative; z-index: 2; }

    .card-top {
      display: flex;
      align-items: flex-start;
      gap: 12px;
    }
    .favicon-wrap {
      width: 34px;
      height: 34px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      display: grid;
      place-items: center;
      flex: none;
      overflow: hidden;
      font-family: var(--display);
      font-weight: 700;
      font-size: 0.9rem;
      color: var(--accent);
    }
    .favicon-wrap img { width: 20px; height: 20px; object-fit: contain; display: block; }
    .card-title-group { min-width: 0; flex: 1; }
    .card h3 {
      margin: 0;
      font-family: var(--display);
      font-size: 1rem;
      font-weight: 700;
      letter-spacing: -0.015em;
      line-height: 1.25;
      color: var(--ink);
    }
    .card-domain {
      margin-top: 2px;
      font-family: var(--mono);
      font-size: 0.72rem;
      color: var(--muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .card-tools { display: flex; gap: 2px; flex: none; }
    .icon-btn {
      width: 30px;
      height: 30px;
      border-radius: 8px;
      border: 0;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
      display: grid;
      place-items: center;
      font-size: 0.95rem;
      transition: background 120ms var(--ease), color 120ms var(--ease), transform 120ms var(--ease);
    }
    .icon-btn:hover { background: var(--surface-2); color: var(--ink); }
    .icon-btn:active { transform: scale(0.92); }
    .icon-btn.saved { color: var(--save); background: var(--save-soft); }

    .card p.desc {
      margin: 0;
      font-size: 0.87rem;
      color: var(--muted);
      flex: 1;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .card-meta {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      font-family: var(--mono);
      font-size: 0.7rem;
      color: var(--muted);
    }
    .tag {
      color: var(--accent);
      background: var(--accent-soft);
      padding: 2px 8px;
      border-radius: 9999px;
      font-weight: 500;
      white-space: nowrap;
      max-width: 190px;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .sub-tag {
      padding: 2px 8px;
      border-radius: 9999px;
      border: 1px solid var(--border);
      white-space: nowrap;
      max-width: 170px;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    /* Compact List View */
    .grid.list-view article.card {
      border: 0;
      border-bottom: 1px solid var(--border);
      border-radius: 0;
      flex-direction: row;
      align-items: center;
      gap: 14px;
      padding: 11px 16px;
    }
    .grid.list-view article.card:last-child { border-bottom: 0; }
    .grid.list-view article.card:hover { transform: none; background: var(--surface-2); }
    .grid.list-view .card-top { min-width: 240px; max-width: 280px; align-items: center; }
    .grid.list-view p.desc { -webkit-line-clamp: 1; font-size: 0.84rem; }
    .grid.list-view .card-meta { flex: none; }
    .grid.list-view .sub-tag { display: none; }

    .load-more { display: flex; justify-content: center; padding: 8px 0 44px; }
    .empty {
      grid-column: 1 / -1;
      text-align: center;
      padding: 56px 16px;
      border: 1px dashed var(--border-strong);
      border-radius: 12px;
      color: var(--muted);
    }

    /* Surprise Dialog */
    dialog.spotlight-modal {
      width: min(92vw, 480px);
      padding: 0;
      border: 1px solid var(--border-strong);
      border-radius: 16px;
      background: var(--surface);
      color: var(--ink);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.25);
    }
    dialog::backdrop { background: rgba(15, 23, 42, 0.55); backdrop-filter: blur(4px); }
    .modal-body { padding: 22px; display: flex; flex-direction: column; gap: 14px; }
    .modal-eyebrow { font-family: var(--mono); font-size: 0.72rem; color: var(--accent); letter-spacing: 0.04em; }
    .modal-head { display: flex; align-items: center; gap: 14px; }
    .modal-head h2 { margin: 0; font-family: var(--display); font-size: 1.3rem; line-height: 1.2; }
    .modal-desc { margin: 0; color: var(--muted); font-size: 0.94rem; }
    .modal-actions { display: flex; gap: 8px; flex-wrap: wrap; padding-top: 6px; }

    /* Toast & Back to Top */
    .toast {
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%) translateY(16px);
      padding: 9px 16px;
      border-radius: 9999px;
      background: var(--ink);
      color: var(--bg);
      font-size: 0.82rem;
      font-weight: 600;
      opacity: 0;
      pointer-events: none;
      transition: opacity 180ms var(--ease), transform 180ms var(--ease);
      z-index: 50;
    }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
    .to-top {
      position: fixed;
      right: 20px;
      bottom: 20px;
      z-index: 30;
    }

    footer.site-footer {
      border-top: 1px solid var(--border);
      padding: 24px 0 40px;
      font-size: 0.84rem;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    footer.site-footer a { color: var(--accent); text-decoration: none; }
    footer.site-footer a:hover { text-decoration: underline; }

    @media (max-width: 900px) {
      .toolbar-grid { grid-template-columns: 1fr 1fr; }
      .search-box { grid-column: 1 / -1; }
      select { max-width: none; width: 100%; }
      .grid.list-view article.card { flex-direction: column; align-items: stretch; gap: 8px; }
      .grid.list-view .card-top { max-width: none; }
    }
    @media (max-width: 640px) {
      header.site-header { padding: 18px 0 14px; }
      .brand-icon { width: 36px; height: 36px; }
      .subtitle { font-size: 0.88rem; }
      .metrics { margin-top: 10px; gap: 12px; }
      .kbd { display: none; }
      .search-box input { padding-right: 14px; }
      .grid { grid-template-columns: 1fr; }
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { transition: none !important; scroll-behavior: auto !important; }
    }
  </style>
</head>
<body>
  <header class="site-header">
    <div class="wrap">
      <div class="header-row">
        <div class="brand">
          <img src="favicon.svg" alt="" class="brand-icon" width="44" height="44">
          <div>
            <h1>One Nomad</h1>
            <p class="subtitle">Curated field guide to the internet's best websites, apps, tools, and brands—built straight from Markdown with zero trackers.</p>
          </div>
        </div>
        <div class="header-actions">
          <button type="button" class="btn" id="saved-filter-btn" aria-pressed="false">Saved (0)</button>
          <button type="button" class="btn" id="surprise-btn">Surprise me</button>
          <button type="button" class="btn" id="theme-btn" aria-label="Toggle color scheme">Theme</button>
          <a class="btn btn-primary" href="https://github.com/aamirmanisa/onenomad" target="_blank" rel="noopener">GitHub</a>
        </div>
      </div>
      <div class="metrics" id="metrics"></div>
    </div>
  </header>

  <section class="spotlight wrap" aria-label="Browse by topic">
    <div class="topic-strip" id="topic-strip" role="group" aria-label="Filter by topic"></div>
  </section>

  <div class="toolbar">
    <div class="wrap">
      <div class="toolbar-grid">
        <div class="search-box">
          <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
          <input id="q" type="search" placeholder="Search links…" autocomplete="off" aria-label="Search directory">
          <span class="kbd" aria-hidden="true">/</span>
        </div>
        <select id="cat-select" aria-label="Filter by category"><option value="">All categories</option></select>
        <select id="sub-select" aria-label="Filter by sub-category" hidden><option value="">All subsections</option></select>
        <select id="sort-select" aria-label="Sort entries">
          <option value="diverse">Sort: Curated mix</option>
          <option value="az">Sort: A → Z</option>
          <option value="za">Sort: Z → A</option>
          <option value="cat">Sort: Category</option>
        </select>
        <div class="view-toggle" role="group" aria-label="Layout view">
          <button type="button" id="view-grid" aria-pressed="true" title="Grid view">Grid</button>
          <button type="button" id="view-list" aria-pressed="false" title="Compact list view">List</button>
        </div>
      </div>
    </div>
  </div>

  <main class="wrap">
    <div class="meta-bar">
      <span id="count-label">Loading directory…</span>
      <div class="meta-actions">
        <button type="button" class="btn" id="export-saved-btn" hidden>Copy saved as Markdown</button>
        <button type="button" class="btn" id="reset-btn" hidden>Reset filters</button>
      </div>
    </div>
    <section class="grid" id="grid" aria-live="polite"></section>
    <div class="load-more">
      <button type="button" class="btn" id="more-btn" hidden>Load more</button>
    </div>
  </main>

  <dialog class="spotlight-modal" id="surprise-modal" aria-labelledby="modal-title">
    <div class="modal-body">
      <div class="modal-eyebrow" id="modal-eyebrow">RANDOM DISCOVERY</div>
      <div class="modal-head">
        <div class="favicon-wrap" id="modal-icon"></div>
        <div>
          <h2 id="modal-title"></h2>
          <div class="card-domain" id="modal-domain"></div>
        </div>
      </div>
      <p class="modal-desc" id="modal-desc"></p>
      <div class="modal-actions">
        <a class="btn btn-primary" id="modal-visit" target="_blank" rel="noopener noreferrer">Visit site ↗</a>
        <button type="button" class="btn" id="modal-save">Save</button>
        <button type="button" class="btn" id="modal-roll">Roll again</button>
        <button type="button" class="btn btn-ghost" id="modal-close">Close</button>
      </div>
    </div>
  </dialog>

  <button type="button" class="btn to-top" id="to-top-btn" hidden>↑ Top</button>
  <div class="toast" id="toast" role="status" aria-live="polite"></div>

  <footer class="wrap site-footer">
    <span>Built from <code>categories/*.md</code> · Companion: <a href="https://aamirmanisa.github.io/Products/">Products (BIFL Catalog)</a></span>
    <span><a href="https://github.com/aamirmanisa/onenomad/blob/main/CONTRIBUTING.md">Contribute</a> · <a href="https://github.com/aamirmanisa/onenomad/blob/main/DESIGN.md">Design System</a> · <a href="https://docs.google.com/forms/d/e/1FAIpQLSftS-21R9QOYEZi1phnTvqxf0--9lWGTgvYrYh7hjnqTY7PNQ/viewform">Suggest a link</a></span>
  </footer>

  <script>
    const PAGE_SIZE = 60;
    const SAVED_KEY = "onenomad-saved-v1";
    const VIEW_KEY = "onenomad-view-v1";

    let allItems = [];
    let diverseItems = [];
    let filtered = [];
    let topicsList = [];
    let shown = PAGE_SIZE;
    let activeTopic = "";
    let activeCategory = "";
    let activeSub = "";
    let activeSort = "diverse";
    let onlySaved = false;
    let currentModalItem = null;
    let savedSet = new Set();

    try {
      const raw = JSON.parse(localStorage.getItem(SAVED_KEY) || "[]");
      if (Array.isArray(raw)) savedSet = new Set(raw);
    } catch (_) {}

    // Theme toggle following system preference + override
    const metaScheme = document.querySelector('meta[name="color-scheme"]');
    const mqDark = window.matchMedia("(prefers-color-scheme: dark)");
    function renderedScheme() {
      return metaScheme.content === "light" || metaScheme.content === "dark"
        ? metaScheme.content : (mqDark.matches ? "dark" : "light");
    }
    function syncThemeLabel() {
      document.getElementById("theme-btn").textContent = renderedScheme() === "dark" ? "Light mode" : "Dark mode";
    }
    document.getElementById("theme-btn").addEventListener("click", () => {
      const target = renderedScheme() === "dark" ? "light" : "dark";
      const sys = mqDark.matches ? "dark" : "light";
      try {
        if (target === sys) {
          localStorage.removeItem("color-scheme");
          metaScheme.content = "light dark";
        } else {
          localStorage.setItem("color-scheme", target);
          metaScheme.content = target;
        }
      } catch (_) { metaScheme.content = target; }
      syncThemeLabel();
    });
    window.addEventListener("storage", (e) => {
      if (e.key === "color-scheme") {
        metaScheme.content = (e.newValue === "light" || e.newValue === "dark") ? e.newValue : "light dark";
        syncThemeLabel();
      }
    });
    mqDark.addEventListener("change", syncThemeLabel);
    syncThemeLabel();

    const qEl = document.getElementById("q");
    const catSelect = document.getElementById("cat-select");
    const subSelect = document.getElementById("sub-select");
    const sortSelect = document.getElementById("sort-select");
    const topicStrip = document.getElementById("topic-strip");
    const gridEl = document.getElementById("grid");
    const countEl = document.getElementById("count-label");
    const moreBtn = document.getElementById("more-btn");
    const resetBtn = document.getElementById("reset-btn");
    const savedFilterBtn = document.getElementById("saved-filter-btn");
    const exportSavedBtn = document.getElementById("export-saved-btn");
    const viewGridBtn = document.getElementById("view-grid");
    const viewListBtn = document.getElementById("view-list");
    const toastEl = document.getElementById("toast");
    const modal = document.getElementById("surprise-modal");

    let toastTimer;
    function showToast(msg) {
      toastEl.textContent = msg;
      toastEl.classList.add("show");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastEl.classList.remove("show"), 1800);
    }

    function persistSaved() {
      try { localStorage.setItem(SAVED_KEY, JSON.stringify([...savedSet])); } catch (_) {}
      savedFilterBtn.textContent = `Saved (${savedSet.size})`;
    }

    function setView(mode) {
      const isList = mode === "list";
      gridEl.classList.toggle("list-view", isList);
      viewGridBtn.setAttribute("aria-pressed", String(!isList));
      viewListBtn.setAttribute("aria-pressed", String(isList));
      try { localStorage.setItem(VIEW_KEY, mode); } catch (_) {}
      syncURL();
    }

    function makeIcon(item, size = 34) {
      const wrap = document.createElement("div");
      wrap.className = "favicon-wrap";
      wrap.style.width = `${size}px`;
      wrap.style.height = `${size}px`;
      const initial = (item.t || item.h || "?").trim().charAt(0).toUpperCase();
      const img = document.createElement("img");
      img.src = `https://www.google.com/s2/favicons?domain=${encodeURIComponent(item.h)}&sz=64`;
      img.alt = "";
      img.loading = "lazy";
      img.decoding = "async";
      img.width = Math.round(size * 0.6);
      img.height = Math.round(size * 0.6);
      img.addEventListener("error", () => {
        wrap.textContent = initial;
      }, { once: true });
      wrap.appendChild(img);
      return wrap;
    }

    function roundRobinByTopic(items) {
      const buckets = new Map();
      items.forEach((it) => {
        const k = it.c;
        if (!buckets.has(k)) buckets.set(k, []);
        buckets.get(k).push(it);
      });
      const queues = [...buckets.values()];
      const out = [];
      let idx = 0;
      while (out.length < items.length) {
        let added = false;
        for (const q of queues) {
          if (idx < q.length) {
            out.push(q[idx]);
            added = true;
          }
        }
        if (!added) break;
        idx++;
      }
      return out;
    }

    function syncURL() {
      const p = new URLSearchParams();
      if (qEl.value.trim()) p.set("q", qEl.value.trim());
      if (activeTopic) p.set("topic", activeTopic);
      if (activeCategory) p.set("cat", activeCategory);
      if (activeSub) p.set("sub", activeSub);
      if (activeSort !== "diverse") p.set("sort", activeSort);
      if (onlySaved) p.set("saved", "1");
      if (gridEl.classList.contains("list-view")) p.set("view", "list");
      const qs = p.toString();
      history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
    }

    function readURL() {
      const p = new URLSearchParams(location.search);
      if (p.get("q")) qEl.value = p.get("q");
      if (p.get("topic")) activeTopic = p.get("topic");
      if (p.get("cat")) activeCategory = p.get("cat");
      if (p.get("sub")) activeSub = p.get("sub");
      if (p.get("sort")) { activeSort = p.get("sort"); sortSelect.value = activeSort; }
      if (p.get("saved") === "1") { onlySaved = true; savedFilterBtn.setAttribute("aria-pressed", "true"); }
      let v = p.get("view");
      if (!v) { try { v = localStorage.getItem(VIEW_KEY); } catch (_) {} }
      if (v === "list") setView("list");
    }

    function renderMetrics(topics, items) {
      const cats = new Set(items.map((x) => x.c)).size;
      const domains = new Set(items.map((x) => x.h)).size;
      const m = document.getElementById("metrics");
      m.replaceChildren();
      [
        [`${items.length.toLocaleString()}`, "entries"],
        [`${cats}`, "categories"],
        [`${topics.length}`, "topic guides"],
        [`${domains.toLocaleString()}`, "unique domains"],
      ].forEach(([num, lbl]) => {
        const s = document.createElement("span");
        const st = document.createElement("strong");
        st.textContent = num + " ";
        s.append(st, document.createTextNode(lbl));
        m.appendChild(s);
      });
    }

    function renderTopics() {
      const counts = new Map();
      allItems.forEach((x) => counts.set(x.tp, (counts.get(x.tp) || 0) + 1));
      topicStrip.replaceChildren();
      [["", allItems.length], ...topicsList.map((t) => [t, counts.get(t) || 0])].forEach(([tp, cnt]) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "topic-chip";
        b.setAttribute("aria-pressed", String(tp === activeTopic));
        const name = document.createElement("span");
        name.textContent = tp || "All topics";
        const c = document.createElement("span");
        c.className = "cnt";
        c.textContent = cnt.toLocaleString();
        b.append(name, c);
        b.addEventListener("click", () => {
          activeTopic = tp;
          activeCategory = "";
          activeSub = "";
          renderTopics();
          populateCategories();
          populateSubs();
          applyFilter();
        });
        topicStrip.appendChild(b);
      });
    }

    function populateCategories() {
      const pool = activeTopic ? allItems.filter((x) => x.tp === activeTopic) : allItems;
      const cats = Array.from(new Set(pool.map((x) => x.c))).sort((a, b) => a.localeCompare(b));
      catSelect.replaceChildren();
      const allOpt = document.createElement("option");
      allOpt.value = "";
      allOpt.textContent = `All categories (${cats.length})`;
      catSelect.appendChild(allOpt);
      cats.forEach((c) => {
        const opt = document.createElement("option");
        opt.value = c;
        opt.textContent = c;
        catSelect.appendChild(opt);
      });
      if (!cats.includes(activeCategory)) activeCategory = "";
      catSelect.value = activeCategory;
    }

    function populateSubs() {
      if (!activeCategory) {
        subSelect.hidden = true;
        activeSub = "";
        return;
      }
      const subs = Array.from(new Set(allItems.filter((x) => x.c === activeCategory && x.s).map((x) => x.s))).sort();
      if (subs.length <= 1) {
        subSelect.hidden = true;
        activeSub = "";
        return;
      }
      subSelect.replaceChildren();
      const opt0 = document.createElement("option");
      opt0.value = "";
      opt0.textContent = `All subsections (${subs.length})`;
      subSelect.appendChild(opt0);
      subs.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = s;
        opt.textContent = s;
        subSelect.appendChild(opt);
      });
      if (!subs.includes(activeSub)) activeSub = "";
      subSelect.value = activeSub;
      subSelect.hidden = false;
    }

    function makeCard(item) {
      const art = document.createElement("article");
      art.className = "card";

      const top = document.createElement("div");
      top.className = "card-top";
      top.appendChild(makeIcon(item));

      const tg = document.createElement("div");
      tg.className = "card-title-group";
      const h3 = document.createElement("h3");
      const a = document.createElement("a");
      a.className = "card-link";
      a.href = item.u;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = item.t;
      h3.appendChild(a);
      const dom = document.createElement("div");
      dom.className = "card-domain";
      dom.textContent = item.h;
      tg.append(h3, dom);

      const tools = document.createElement("div");
      tools.className = "card-tools";

      const saveBtn = document.createElement("button");
      saveBtn.type = "button";
      const isSaved = savedSet.has(item.u);
      saveBtn.className = isSaved ? "icon-btn saved" : "icon-btn";
      saveBtn.title = isSaved ? "Remove bookmark" : "Save bookmark";
      saveBtn.setAttribute("aria-label", isSaved ? `Remove ${item.t} from saved` : `Save ${item.t}`);
      saveBtn.textContent = isSaved ? "★" : "☆";
      saveBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (savedSet.has(item.u)) {
          savedSet.delete(item.u);
          showToast("Removed from saved");
        } else {
          savedSet.add(item.u);
          showToast("Saved bookmark");
        }
        persistSaved();
        if (onlySaved) applyFilter();
        else {
          const now = savedSet.has(item.u);
          saveBtn.className = now ? "icon-btn saved" : "icon-btn";
          saveBtn.textContent = now ? "★" : "☆";
        }
      });

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "icon-btn";
      copyBtn.title = "Copy link";
      copyBtn.setAttribute("aria-label", `Copy URL for ${item.t}`);
      copyBtn.textContent = "⧉";
      copyBtn.addEventListener("click", async (e) => {
        e.preventDefault();
        e.stopPropagation();
        try {
          await navigator.clipboard.writeText(item.u);
          showToast("Copied link");
        } catch (_) {
          showToast(item.u);
        }
      });

      tools.append(saveBtn, copyBtn);
      top.append(tg, tools);

      const desc = document.createElement("p");
      desc.className = "desc";
      desc.textContent = item.d || item.s || item.c;

      const meta = document.createElement("div");
      meta.className = "card-meta";
      const tag = document.createElement("span");
      tag.className = "tag";
      tag.textContent = item.c;
      meta.appendChild(tag);
      if (item.s) {
        const sub = document.createElement("span");
        sub.className = "sub-tag";
        sub.textContent = item.s;
        meta.appendChild(sub);
      }

      art.append(top, desc, meta);
      return art;
    }

    function render(resetShown = false) {
      if (resetShown) shown = PAGE_SIZE;
      const slice = filtered.slice(0, shown);
      gridEl.replaceChildren();
      if (!slice.length) {
        const div = document.createElement("div");
        div.className = "empty";
        div.textContent = onlySaved && !savedSet.size
          ? "No saved bookmarks yet. Click ☆ on any card to build your personal list."
          : "No matching entries found. Try another search or reset your filters.";
        gridEl.appendChild(div);
      } else {
        const frag = document.createDocumentFragment();
        slice.forEach((it) => frag.appendChild(makeCard(it)));
        gridEl.appendChild(frag);
      }
      countEl.textContent = `Showing ${slice.length.toLocaleString()} of ${filtered.length.toLocaleString()} entries`;
      moreBtn.hidden = shown >= filtered.length;
      const hasFilter = Boolean(qEl.value.trim() || activeTopic || activeCategory || activeSub || onlySaved || activeSort !== "diverse");
      resetBtn.hidden = !hasFilter;
      exportSavedBtn.hidden = !(onlySaved && savedSet.size > 0);
    }

    function applyFilter() {
      const terms = qEl.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const base = activeSort === "diverse" ? diverseItems : allItems;
      filtered = base.filter((item) => {
        if (onlySaved && !savedSet.has(item.u)) return false;
        if (activeTopic && item.tp !== activeTopic) return false;
        if (activeCategory && item.c !== activeCategory) return false;
        if (activeSub && item.s !== activeSub) return false;
        if (!terms.length) return true;
        const hay = `${item.t} ${item.d} ${item.c} ${item.s} ${item.h} ${item.tp}`.toLowerCase();
        return terms.every((t) => hay.includes(t));
      });
      if (activeSort === "az") filtered.sort((a, b) => a.t.localeCompare(b.t));
      else if (activeSort === "za") filtered.sort((a, b) => b.t.localeCompare(a.t));
      else if (activeSort === "cat") filtered.sort((a, b) => a.c.localeCompare(b.c) || a.t.localeCompare(b.t));
      syncURL();
      render(true);
    }

    function openSurprise() {
      const pool = filtered.length ? filtered : allItems;
      if (!pool.length) return;
      currentModalItem = pool[Math.floor(Math.random() * pool.length)];
      document.getElementById("modal-eyebrow").textContent = `${currentModalItem.c.toUpperCase()}${currentModalItem.s ? " · " + currentModalItem.s.toUpperCase() : ""}`;
      document.getElementById("modal-title").textContent = currentModalItem.t;
      document.getElementById("modal-domain").textContent = currentModalItem.h;
      document.getElementById("modal-desc").textContent = currentModalItem.d;
      document.getElementById("modal-visit").href = currentModalItem.u;
      const iconWrap = document.getElementById("modal-icon");
      iconWrap.replaceWith(Object.assign(makeIcon(currentModalItem, 44), { id: "modal-icon" }));
      const ms = document.getElementById("modal-save");
      ms.textContent = savedSet.has(currentModalItem.u) ? "Saved ★" : "Save ☆";
      if (!modal.open) modal.showModal();
    }

    qEl.addEventListener("input", applyFilter);
    catSelect.addEventListener("change", () => {
      activeCategory = catSelect.value;
      activeSub = "";
      populateSubs();
      applyFilter();
    });
    subSelect.addEventListener("change", () => { activeSub = subSelect.value; applyFilter(); });
    sortSelect.addEventListener("change", () => { activeSort = sortSelect.value; applyFilter(); });
    viewGridBtn.addEventListener("click", () => setView("grid"));
    viewListBtn.addEventListener("click", () => setView("list"));
    moreBtn.addEventListener("click", () => { shown += PAGE_SIZE; render(false); });
    savedFilterBtn.addEventListener("click", () => {
      onlySaved = !onlySaved;
      savedFilterBtn.setAttribute("aria-pressed", String(onlySaved));
      applyFilter();
    });
    exportSavedBtn.addEventListener("click", async () => {
      const md = allItems
        .filter((x) => savedSet.has(x.u))
        .map((x) => `- [${x.t}](${x.u}) — ${x.d}`)
        .join("\n");
      try {
        await navigator.clipboard.writeText(md);
        showToast(`Copied ${savedSet.size} links as Markdown`);
      } catch (_) {
        showToast("Clipboard blocked");
      }
    });
    resetBtn.addEventListener("click", () => {
      qEl.value = "";
      activeTopic = "";
      activeCategory = "";
      activeSub = "";
      activeSort = "diverse";
      onlySaved = false;
      sortSelect.value = "diverse";
      savedFilterBtn.setAttribute("aria-pressed", "false");
      renderTopics();
      populateCategories();
      populateSubs();
      applyFilter();
    });
    document.getElementById("surprise-btn").addEventListener("click", openSurprise);
    document.getElementById("modal-roll").addEventListener("click", openSurprise);
    document.getElementById("modal-close").addEventListener("click", () => modal.close());
    document.getElementById("modal-save").addEventListener("click", () => {
      if (!currentModalItem) return;
      if (savedSet.has(currentModalItem.u)) savedSet.delete(currentModalItem.u);
      else savedSet.add(currentModalItem.u);
      persistSaved();
      document.getElementById("modal-save").textContent = savedSet.has(currentModalItem.u) ? "Saved ★" : "Save ☆";
      render(false);
    });
    modal.addEventListener("click", (e) => { if (e.target === modal) modal.close(); });

    const toTopBtn = document.getElementById("to-top-btn");
    window.addEventListener("scroll", () => { toTopBtn.hidden = window.scrollY < 600; }, { passive: true });
    toTopBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== qEl && !e.metaKey && !e.ctrlKey && !modal.open) {
        e.preventDefault();
        qEl.focus();
      } else if (e.key === "Escape" && document.activeElement === qEl) {
        qEl.value = "";
        applyFilter();
        qEl.blur();
      }
    });

    fetch("data.json")
      .then((r) => r.json())
      .then((data) => {
        topicsList = data.topics;
        allItems = data.items;
        diverseItems = roundRobinByTopic(allItems);
        qEl.placeholder = window.innerWidth <= 640
          ? `Search ${allItems.length.toLocaleString()} links…`
          : `Search ${allItems.length.toLocaleString()} links, domains, or categories…`;
        persistSaved();
        readURL();
        renderMetrics(topicsList, allItems);
        renderTopics();
        populateCategories();
        populateSubs();
        applyFilter();
      })
      .catch(() => {
        countEl.textContent = "Failed to load directory data.";
      });
  </script>
</body>
</html>
"""


def main():
    topics, items = parse_categories()
    with open(os.path.join(OUT_DIR, "data.json"), "w", encoding="utf-8") as f:
        json.dump({"topics": topics, "items": items}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(HTML)
    with open(os.path.join(OUT_DIR, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON_SVG)
    print(f"Built One Nomad site: {len(items)} items across {len(topics)} topics -> {OUT_DIR}")


if __name__ == "__main__":
    main()
