#!/usr/bin/env python3
"""Build a searchable static site for One Nomad directly from categories/*.md."""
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
  <meta name="description" content="Searchable directory of 3,600+ curated websites, tools, apps, and brands across 93 categories.">
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#F7F6F2, #0B1120);
      --surface: light-dark(#FFFFFF, #111827);
      --ink: light-dark(#0F172A, #F1F5F9);
      --muted: light-dark(#475569, #94A3B8);
      --border: light-dark(#E2E8F0, #1E293B);
      --accent: light-dark(#0F766E, #2DD4BF);
      --accent-soft: light-dark(#CCFBF1, rgba(45, 212, 191, 0.14));
      --accent-ink: light-dark(#FFFFFF, #042F2E);
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, sans-serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }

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
    .wrap {
      max-width: 1120px;
      margin: 0 auto;
      padding: 0 20px;
    }
    header.hero {
      padding: 36px 0 20px;
      border-bottom: 1px solid var(--border);
    }
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .brand-mark {
      width: 32px;
      height: 5px;
      border-radius: 3px;
      background: var(--accent);
      display: inline-block;
    }
    h1 {
      margin: 0;
      font-size: clamp(1.75rem, 3.2vw, 2.35rem);
      letter-spacing: -0.03em;
      font-weight: 800;
    }
    .subtitle {
      margin: 10px 0 0;
      color: var(--muted);
      font-size: 1rem;
      max-width: 68ch;
    }
    .actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .btn {
      font: inherit;
      font-size: 0.85rem;
      font-weight: 600;
      padding: 8px 14px;
      border-radius: 9999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: border-color 140ms ease, color 140ms ease;
    }
    .btn:hover, .btn:focus-visible {
      border-color: var(--accent);
      color: var(--accent);
      outline: none;
    }
    .btn-primary {
      background: var(--accent);
      color: var(--accent-ink);
      border-color: var(--accent);
    }
    .btn-primary:hover, .btn-primary:focus-visible {
      opacity: 0.92;
      color: var(--accent-ink);
    }
    .stats {
      margin-top: 16px;
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      font-family: var(--mono);
      font-size: 0.78rem;
      color: var(--muted);
    }
    .stat-pill {
      padding: 4px 10px;
      border-radius: 9999px;
      border: 1px solid var(--border);
      background: var(--surface);
    }
    .controls {
      position: sticky;
      top: 0;
      z-index: 20;
      background: color-mix(in srgb, var(--bg) 92%, transparent);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
      padding: 14px 0 12px;
    }
    .search-row {
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 10px;
      align-items: center;
    }
    .search-box {
      position: relative;
      display: flex;
      align-items: center;
    }
    .search-box input {
      width: 100%;
      font: inherit;
      font-size: 0.95rem;
      padding: 11px 44px 11px 16px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
    }
    .search-box input:focus {
      outline: 2px solid var(--accent);
      outline-offset: -1px;
      border-color: transparent;
    }
    .kbd {
      position: absolute;
      right: 12px;
      font-family: var(--mono);
      font-size: 0.75rem;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 1px 6px;
      pointer-events: none;
    }
    select {
      font: inherit;
      font-size: 0.88rem;
      padding: 11px 12px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      max-width: 240px;
    }
    .pills {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      margin-top: 10px;
    }
    .pill {
      font: inherit;
      font-size: 0.8rem;
      font-weight: 500;
      padding: 5px 12px;
      border-radius: 9999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      cursor: pointer;
    }
    .pill:hover { border-color: var(--accent); color: var(--ink); }
    .pill[aria-pressed="true"] {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
      font-weight: 600;
    }
    .meta-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 16px 0 8px;
      font-size: 0.85rem;
      color: var(--muted);
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 14px;
      padding-bottom: 24px;
    }
    a.card-wrap {
      text-decoration: none;
      color: inherit;
      display: block;
      border-radius: 12px;
    }
    a.card-wrap:focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }
    article.card {
      height: 100%;
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 16px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      transition: border-color 140ms ease, transform 140ms ease;
    }
    a.card-wrap:hover article.card {
      border-color: var(--accent);
      transform: translateY(-1px);
    }
    article.card h3 {
      margin: 0;
      font-size: 1rem;
      font-weight: 700;
      letter-spacing: -0.015em;
      color: var(--ink);
    }
    article.card p {
      margin: 0;
      font-size: 0.88rem;
      color: var(--muted);
      flex: 1;
    }
    article.card footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding-top: 6px;
      font-family: var(--mono);
      font-size: 0.72rem;
      color: var(--muted);
    }
    .cat-tag {
      color: var(--accent);
      background: var(--accent-soft);
      padding: 2px 8px;
      border-radius: 9999px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 170px;
    }
    .domain {
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .load-more {
      display: flex;
      justify-content: center;
      padding: 8px 0 48px;
    }
    .empty {
      text-align: center;
      padding: 48px 16px;
      color: var(--muted);
      grid-column: 1 / -1;
    }
    footer.site-footer {
      border-top: 1px solid var(--border);
      padding: 24px 0 40px;
      font-size: 0.85rem;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    footer.site-footer a { color: var(--accent); text-decoration: none; }
    footer.site-footer a:hover { text-decoration: underline; }
    @media (max-width: 640px) {
      .search-row { grid-template-columns: 1fr; }
      select { max-width: none; width: 100%; }
    }
  </style>
</head>
<body>
  <header class="hero">
    <div class="wrap">
      <div class="topbar">
        <div class="brand">
          <span class="brand-mark" aria-hidden="true"></span>
          <h1>One Nomad</h1>
        </div>
        <div class="actions">
          <button type="button" class="btn" id="surprise-btn">Surprise me</button>
          <button type="button" class="btn" id="theme-btn" aria-label="Toggle color scheme">Theme</button>
          <a class="btn btn-primary" href="https://github.com/aamirmanisa/onenomad" target="_blank" rel="noopener">GitHub</a>
        </div>
      </div>
      <p class="subtitle">A curated field guide to the internet's best websites, tools, apps, and brands. Generated directly from Markdown—zero trackers, instant local search.</p>
      <div class="stats" id="stats"></div>
    </div>
  </header>

  <div class="controls">
    <div class="wrap">
      <div class="search-row">
        <div class="search-box">
          <input id="q" type="search" placeholder="Search 3,600+ links, domains, or descriptions…" autocomplete="off" aria-label="Search directory">
          <span class="kbd" aria-hidden="true">/</span>
        </div>
        <select id="cat-select" aria-label="Filter by category">
          <option value="">All categories</option>
        </select>
      </div>
      <div class="pills" id="topic-pills" role="group" aria-label="Filter by topic"></div>
    </div>
  </div>

  <main class="wrap">
    <div class="meta-bar">
      <span id="count-label">Loading directory…</span>
      <button type="button" class="btn" id="reset-btn" hidden>Reset filters</button>
    </div>
    <section class="grid" id="grid" aria-live="polite"></section>
    <div class="load-more">
      <button type="button" class="btn" id="more-btn" hidden>Load more</button>
    </div>
  </main>

  <footer class="wrap site-footer">
    <span>Built from <code>categories/*.md</code> · Companion: <a href="https://aamirmanisa.github.io/Products/">Products (BIFL Catalog)</a></span>
    <span><a href="https://github.com/aamirmanisa/onenomad/blob/main/CONTRIBUTING.md">Contribute</a> · <a href="https://github.com/aamirmanisa/onenomad/blob/main/DESIGN.md">Design System</a></span>
  </footer>

  <script>
    const PAGE_SIZE = 60;
    let allItems = [];
    let filtered = [];
    let shown = PAGE_SIZE;
    let activeTopic = "";
    let activeCategory = "";

    const metaScheme = document.querySelector('meta[name="color-scheme"]');
    const mqDark = window.matchMedia("(prefers-color-scheme: dark)");
    function renderedScheme() {
      const c = metaScheme.content;
      if (c === "light" || c === "dark") return c;
      return mqDark.matches ? "dark" : "light";
    }
    function syncThemeLabel() {
      const btn = document.getElementById("theme-btn");
      btn.textContent = renderedScheme() === "dark" ? "Light mode" : "Dark mode";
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
      } catch (_) {
        metaScheme.content = target;
      }
      syncThemeLabel();
    });
    window.addEventListener("storage", (e) => {
      if (e.key === "color-scheme") {
        metaScheme.content = e.newValue === "light" || e.newValue === "dark" ? e.newValue : "light dark";
        syncThemeLabel();
      }
    });
    mqDark.addEventListener("change", syncThemeLabel);
    syncThemeLabel();

    const qEl = document.getElementById("q");
    const catSelect = document.getElementById("cat-select");
    const pillsEl = document.getElementById("topic-pills");
    const gridEl = document.getElementById("grid");
    const countEl = document.getElementById("count-label");
    const moreBtn = document.getElementById("more-btn");
    const resetBtn = document.getElementById("reset-btn");

    function renderStats(topics, items) {
      const cats = new Set(items.map((x) => x.c)).size;
      const stats = document.getElementById("stats");
      stats.replaceChildren();
      [
        `${items.length.toLocaleString()} entries`,
        `${cats} categories`,
        `${topics.length} topic guides`,
      ].forEach((txt) => {
        const span = document.createElement("span");
        span.className = "stat-pill";
        span.textContent = txt;
        stats.appendChild(span);
      });
    }

    function populateCategories() {
      const pool = activeTopic ? allItems.filter((x) => x.tp === activeTopic) : allItems;
      const cats = Array.from(new Set(pool.map((x) => x.c))).sort((a, b) => a.localeCompare(b));
      const prev = activeCategory;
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
      if (cats.includes(prev)) {
        catSelect.value = prev;
      } else {
        activeCategory = "";
        catSelect.value = "";
      }
    }

    function makeCard(item) {
      const a = document.createElement("a");
      a.className = "card-wrap";
      a.href = item.u;
      a.target = "_blank";
      a.rel = "noopener noreferrer";

      const art = document.createElement("article");
      art.className = "card";

      const h3 = document.createElement("h3");
      h3.textContent = item.t;

      const p = document.createElement("p");
      p.textContent = item.d || item.s || item.c;

      const foot = document.createElement("footer");
      const tag = document.createElement("span");
      tag.className = "cat-tag";
      tag.textContent = item.c;
      const dom = document.createElement("span");
      dom.className = "domain";
      dom.textContent = item.h;
      foot.append(tag, dom);

      art.append(h3, p, foot);
      a.appendChild(art);
      return a;
    }

    function render(resetShown = false) {
      if (resetShown) shown = PAGE_SIZE;
      const slice = filtered.slice(0, shown);
      gridEl.replaceChildren();
      if (!slice.length) {
        const div = document.createElement("div");
        div.className = "empty";
        div.textContent = "No matching entries found. Try a broader search or clear your filters.";
        gridEl.appendChild(div);
      } else {
        const frag = document.createDocumentFragment();
        slice.forEach((item) => frag.appendChild(makeCard(item)));
        gridEl.appendChild(frag);
      }
      countEl.textContent = `Showing ${slice.length.toLocaleString()} of ${filtered.length.toLocaleString()} entries`;
      moreBtn.hidden = shown >= filtered.length;
      resetBtn.hidden = !(qEl.value.trim() || activeTopic || activeCategory);
    }

    function applyFilter() {
      const terms = qEl.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      filtered = allItems.filter((item) => {
        if (activeTopic && item.tp !== activeTopic) return false;
        if (activeCategory && item.c !== activeCategory) return false;
        if (!terms.length) return true;
        const hay = `${item.t} ${item.d} ${item.c} ${item.s} ${item.h}`.toLowerCase();
        return terms.every((t) => hay.includes(t));
      });
      render(true);
    }

    function renderTopicPills(topics) {
      pillsEl.replaceChildren();
      ["", ...topics].forEach((tp) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "pill";
        b.textContent = tp || "All topics";
        b.setAttribute("aria-pressed", tp === activeTopic ? "true" : "false");
        b.addEventListener("click", () => {
          activeTopic = tp;
          Array.from(pillsEl.children).forEach((el, i) => {
            const val = i === 0 ? "" : topics[i - 1];
            el.setAttribute("aria-pressed", val === activeTopic ? "true" : "false");
          });
          populateCategories();
          applyFilter();
        });
        pillsEl.appendChild(b);
      });
    }

    qEl.addEventListener("input", applyFilter);
    catSelect.addEventListener("change", () => {
      activeCategory = catSelect.value;
      applyFilter();
    });
    moreBtn.addEventListener("click", () => {
      shown += PAGE_SIZE;
      render(false);
    });
    resetBtn.addEventListener("click", () => {
      qEl.value = "";
      activeTopic = "";
      activeCategory = "";
      Array.from(pillsEl.children).forEach((el, i) => {
        el.setAttribute("aria-pressed", i === 0 ? "true" : "false");
      });
      populateCategories();
      applyFilter();
    });
    document.getElementById("surprise-btn").addEventListener("click", () => {
      const pool = filtered.length ? filtered : allItems;
      if (!pool.length) return;
      const pick = pool[Math.floor(Math.random() * pool.length)];
      window.open(pick.u, "_blank", "noopener,noreferrer");
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== qEl && !e.metaKey && !e.ctrlKey) {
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
        allItems = data.items;
        renderStats(data.topics, allItems);
        renderTopicPills(data.topics);
        populateCategories();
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
    data_path = os.path.join(OUT_DIR, "data.json")
    html_path = os.path.join(OUT_DIR, "index.html")
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump({"topics": topics, "items": items}, f, ensure_ascii=False, separators=(",", ":"))
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(HTML)
    print(f"Built One Nomad site: {len(items)} items across {len(topics)} topics -> {OUT_DIR}")


if __name__ == "__main__":
    main()
