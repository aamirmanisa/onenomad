#!/usr/bin/env python3
"""Add a validated curated link to the matching category markdown file."""
import argparse
import glob
import os
import re
import subprocess
import sys
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRACKING_KEYS = {"fbclid", "gclid", "ref", "pli", "usp"}
LINK_RE = re.compile(r"^\s*[-*+]\s+\[([^\]]+)\]\((https?://[^)]+)\)(.*)$")


def strip_tracking_params(url: str) -> str:
    parsed = urlparse(url.strip())
    if not parsed.query:
        cleaned = url.strip()
    else:
        kept = []
        for k, v in parse_qsl(parsed.query, keep_blank_values=True):
            kl = k.lower()
            if kl.startswith("utm_"):
                continue
            if kl == "pli" and v == "1":
                continue
            if kl == "usp" and v == "preview":
                continue
            if kl in {"fbclid", "gclid"}:
                continue
            kept.append((k, v))
        cleaned = urlunparse(parsed._replace(query=urlencode(kept, doseq=True)))
    # Percent-encode literal parentheses for clean Markdown links
    return cleaned.replace("(", "%28").replace(")", "%29")


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower().removeprefix("www.")
    path = parsed.path.rstrip("/")
    return f"{parsed.scheme.lower()}://{host}{path}".lower()


def find_duplicate(norm_url: str):
    for path in sorted(glob.glob(os.path.join(ROOT, "categories", "*.md"))):
        rel = os.path.relpath(path, ROOT)
        with open(path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, 1):
                m = LINK_RE.match(line)
                if m and normalize_url(m.group(2)) == norm_url:
                    return f"{rel}:L{line_no} ({m.group(1)})"
    return None


def find_category(category_name: str):
    target_lower = category_name.strip().lower()
    for path in sorted(glob.glob(os.path.join(ROOT, "categories", "*.md"))):
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
        for i, line in enumerate(lines):
            if line.startswith("## "):
                heading = line[3:].strip()
                if heading.lower() == target_lower:
                    return path, lines, i, heading
    return None, None, None, None


def format_desc(desc: str) -> str:
    d = desc.strip()
    if not d:
        return d
    if d[-1] not in ".!?":
        d += "."
    return d


def insert_entry(lines: list[str], heading_idx: int, entry_line: str) -> int:
    # Find end of the ## Category section (before next ## heading or EOF)
    end_idx = len(lines)
    for i in range(heading_idx + 1, len(lines)):
        if lines[i].startswith("## "):
            end_idx = i
            break

    # Insert right after the last bullet in the section (or after the heading if empty)
    last_bullet_idx = None
    for i in range(heading_idx + 1, end_idx):
        if re.match(r"^\s*[-*+]\s+", lines[i]):
            last_bullet_idx = i

    if last_bullet_idx is not None:
        insert_at = last_bullet_idx + 1
        lines.insert(insert_at, entry_line)
        return insert_at

    insert_at = heading_idx + 1
    if insert_at < len(lines) and lines[insert_at].strip() == "":
        insert_at += 1
    lines.insert(insert_at, entry_line)
    return insert_at


def main():
    parser = argparse.ArgumentParser(description="Add a curated link to One Nomad.")
    parser.add_argument("--title", required=True, help="Display title of the site/tool.")
    parser.add_argument("--url", required=True, help="Canonical HTTPS URL.")
    parser.add_argument("--desc", required=True, help="Concise one-line description.")
    parser.add_argument("--category", required=True, help="Exact ## Category heading name.")
    parser.add_argument("--dry-run", action="store_true", help="Preview change without modifying files.")
    args = parser.parse_args()

    title = args.title.strip()
    url = strip_tracking_params(args.url)
    desc = format_desc(args.desc)

    if not url.startswith("https://"):
        print(f"ERROR: URL must start with https:// (got: {url})", file=sys.stderr)
        sys.exit(1)

    if "chrome.google.com/webstore/" in url:
        print("ERROR: Use chromewebstore.google.com instead of legacy chrome.google.com/webstore/.", file=sys.stderr)
        sys.exit(1)

    dup = find_duplicate(normalize_url(url))
    if dup:
        print(f"ERROR: Duplicate URL already listed at {dup}", file=sys.stderr)
        sys.exit(1)

    path, lines, heading_idx, actual_heading = find_category(args.category)
    if not path:
        print(f"ERROR: Category not found: {args.category}", file=sys.stderr)
        sys.exit(1)

    entry_line = f"- [{title}]({url}) — {desc}"
    insert_at = insert_entry(lines, heading_idx, entry_line)
    rel = os.path.relpath(path, ROOT)

    if args.dry_run:
        print(f"[DRY RUN] Would insert into {rel} under '## {actual_heading}' (line {insert_at + 1}):")
        print(f"  {entry_line}")
        return

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Added to {rel} (## {actual_heading}, line {insert_at + 1}): {entry_line}")

    res = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sync_stats.py")], cwd=ROOT)
    if res.returncode != 0:
        sys.exit(res.returncode)


if __name__ == "__main__":
    main()
