#!/usr/bin/env python3
"""Synchronize One Nomad directory stats across README.md and hero SVGs.

Counts actual linked entries and categories in categories/*.md so README.md,
assets/hero-light.svg, and assets/hero-dark.svg always match site/data.json.
Also reports non-link bold note bullets (e.g. UDP TV, George Hotz) without
modifying or deleting them.
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK_RE = re.compile(r"^\s*[-*+]\s+\[([^\]]+)\]\((https?://[^)]+)\)(.*)$")
BULLET_RE = re.compile(r"^\s*[-*+]\s+")


def collect_stats():
    """Return (topic_stats_dict, total_topics, total_cats, total_links, notes)."""
    topic_stats = {}
    total_cats = 0
    total_links = 0
    notes = []

    for path in sorted(glob.glob(os.path.join(ROOT, "categories", "*.md"))):
        rel = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()

        topic = ""
        h2 = ""
        cats = 0
        links = 0
        for line_no, line in enumerate(lines, 1):
            if line.startswith("# "):
                topic = line[2:].strip()
            elif line.startswith("## "):
                t = line[3:].strip()
                h2 = "" if t.lower() == "contents" else t
                if h2:
                    cats += 1
            elif h2 and BULLET_RE.match(line):
                if LINK_RE.match(line):
                    links += 1
                else:
                    notes.append(f"categories/{rel}:L{line_no}: {line.strip()}")

        topic_stats[f"categories/{rel}"] = {
            "topic": topic,
            "categories": cats,
            "links": links,
        }
        total_cats += cats
        total_links += links

    return topic_stats, len(topic_stats), total_cats, total_links, notes


def update_readme(content: str, topic_stats: dict, total_cats: int, total_links: int) -> str:
    links_comma = f"{total_links:,}"
    links_url = links_comma.replace(",", "%2C")

    # Hero image alt text
    content = re.sub(
        r'alt="One Nomad — Curated directory of [\d,]+ links across \d+ categories"',
        f'alt="One Nomad — Curated directory of {links_comma} links across {total_cats} categories"',
        content,
    )

    # Shields badges for Entries and Categories
    content = re.sub(
        r'https://img\.shields\.io/badge/Entries-[\d%A-Z,]+-0F172A\?style=flat-square" alt="[\d,]+ Entries"',
        f'https://img.shields.io/badge/Entries-{links_url}-0F172A?style=flat-square" alt="{links_comma} Entries"',
        content,
    )
    content = re.sub(
        r'https://img\.shields\.io/badge/Categories-\d+-0F172A\?style=flat-square" alt="\d+ Categories"',
        f'https://img.shields.io/badge/Categories-{total_cats}-0F172A?style=flat-square" alt="{total_cats} Categories"',
        content,
    )

    # Start Here table count for Artificial Intelligence (if present)
    ai_path = os.path.join(ROOT, "categories", "ai-tech-and-dev.md")
    if os.path.exists(ai_path):
        ai_count = count_category_links(ai_path, "Artificial Intelligence")
        if ai_count is not None:
            content = re.sub(
                r"(\|\s*\*\*\[Artificial Intelligence\]\(categories/ai-tech-and-dev\.md#artificial-intelligence\)\*\*\s*\|\s*)\d+(\s+curated AI tools)",
                rf"\g<1>{ai_count}\g<2>",
                content,
            )

    # Browse by Topic table rows
    for rel_path, info in topic_stats.items():
        pat = re.compile(
            rf"^(\|\s*\[[^\]]+\]\({re.escape(rel_path)}\)\s*\|\s*)\d+(\s*\|\s*)[\d,]+(\s*\|)$",
            re.MULTILINE,
        )
        content = pat.sub(
            rf"\g<1>{info['categories']}\g<2>{info['links']:,}\g<3>",
            content,
        )

    # All N Categories heading
    content = re.sub(
        r"^## All \d+ Categories \(A–Z\)$",
        f"## All {total_cats} Categories (A–Z)",
        content,
        flags=re.MULTILINE,
    )

    return content


def count_category_links(path: str, category_name: str):
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    in_cat = False
    count = 0
    found = False
    for line in lines:
        if line.startswith("## "):
            t = line[3:].strip()
            in_cat = t == category_name
            if in_cat:
                found = True
        elif in_cat and LINK_RE.match(line):
            count += 1
    return count if found else None


def update_hero_svg(content: str, total_topics: int, total_cats: int, total_links: int) -> str:
    links_comma = f"{total_links:,}"
    content = re.sub(
        r'aria-label="One Nomad — Curated directory of [^"]* across \d+ categories"',
        f'aria-label="One Nomad — Curated directory of 3,500+ websites, tools, apps, and brands across {total_cats} categories"',
        content,
    )
    content = re.sub(r">[\d,]+ LINKS</text>", f">{links_comma} LINKS</text>", content)
    content = re.sub(r">\d+ CATEGORIES</text>", f">{total_cats} CATEGORIES</text>", content)
    content = re.sub(r">\d+ TOPIC GUIDES</text>", f">{total_topics} TOPIC GUIDES</text>", content)
    return content


def main():
    parser = argparse.ArgumentParser(description="Sync directory counts across README and hero SVGs.")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any file is out of sync.")
    args = parser.parse_args()

    topic_stats, total_topics, total_cats, total_links, notes = collect_stats()

    targets = [
        (os.path.join(ROOT, "README.md"), lambda c: update_readme(c, topic_stats, total_cats, total_links)),
        (os.path.join(ROOT, "assets", "hero-light.svg"), lambda c: update_hero_svg(c, total_topics, total_cats, total_links)),
        (os.path.join(ROOT, "assets", "hero-dark.svg"), lambda c: update_hero_svg(c, total_topics, total_cats, total_links)),
    ]

    out_of_sync = []
    updated = []

    for path, transform in targets:
        if not os.path.exists(path):
            print(f"WARN: missing target file {path}", file=sys.stderr)
            continue
        with open(path, "r", encoding="utf-8") as f:
            old = f.read()
        new = transform(old)
        rel = os.path.relpath(path, ROOT)
        if new != old:
            if args.check:
                out_of_sync.append(rel)
            else:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new)
                updated.append(rel)

    note_suffix = f" (+ {len(notes)} non-link note bullet(s) preserved)" if notes else ""
    summary = f"{total_links:,} linked entries across {total_cats} categories / {total_topics} topics{note_suffix}"

    if args.check:
        if out_of_sync:
            print(f"OUT OF SYNC ({summary}): {', '.join(out_of_sync)}")
            print("Run: python3 scripts/sync_stats.py")
            sys.exit(1)
        print(f"OK: stats in sync ({summary}).")
        return

    if updated:
        print(f"Updated {', '.join(updated)} ({summary}).")
    else:
        print(f"Already in sync ({summary}).")


if __name__ == "__main__":
    main()
