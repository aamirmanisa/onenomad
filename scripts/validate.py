#!/usr/bin/env python3
"""Validate One Nomad directory markdown files, links, duplicates, and stats."""
from collections import defaultdict
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED_FILES = ["README.md", "CONTRIBUTING.md", "DESIGN.md"]
TRACKING_RE = re.compile(r"[?&](?:utm_[^=&]*|fbclid|gclid|pli=1|usp=preview)(?:=|$|&)", re.I)


def slugify(text: str) -> str:
    s = text.lower()
    s = re.sub(r"`|\*\*|\*|__|_", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[^\w\s-]", "", s, flags=re.U)
    s = re.sub(r"\s+", "-", s.strip())
    return s


def main():
    errors = []

    for req in REQUIRED_FILES:
        if not os.path.exists(os.path.join(ROOT, req)):
            errors.append(f"Missing required file: {req}")

    cat_files = sorted(glob.glob(os.path.join(ROOT, "categories", "*.md")))
    if not cat_files:
        errors.append("No category markdown files found under categories/")

    md_files = [
        os.path.normpath(os.path.relpath(p, ROOT))
        for p in ([os.path.join(ROOT, f) for f in REQUIRED_FILES if os.path.exists(os.path.join(ROOT, f))] + cat_files)
    ]

    # Pre-compute heading anchors for every validated markdown file
    file_anchors = {}
    for rel in md_files:
        full = os.path.join(ROOT, rel)
        with open(full, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
        anchors = set()
        seen = defaultdict(int)
        for line in lines:
            m = re.match(r"^(#{1,6})\s+(.*)$", line)
            if m:
                sl = slugify(m.group(2).strip())
                anchors.add(f"{sl}-{seen[sl]}" if seen[sl] else sl)
                seen[sl] += 1
        file_anchors[rel] = anchors

    url_locations = defaultdict(list)

    for rel in md_files:
        full = os.path.join(ROOT, rel)
        is_category = rel.startswith("categories" + os.sep)
        base_dir = os.path.dirname(rel)

        with open(full, "r", encoding="utf-8") as f:
            lines = f.read().splitlines()

        in_code_block = False
        for i, line in enumerate(lines, 1):
            if line.strip().startswith("```"):
                in_code_block = not in_code_block
                continue
            if line != line.rstrip():
                errors.append(f"{rel}:L{i}: trailing whitespace")
            if in_code_block:
                continue

            for m in re.finditer(r"\[([^\]]*)\]\(([^)]*)\)", line):
                text, url = m.group(1), m.group(2).strip()
                if not text.strip():
                    errors.append(f"{rel}:L{i}: empty link text for {url}")
                if not url:
                    errors.append(f"{rel}:L{i}: empty URL for [{text}]")
                elif url.startswith("#"):
                    if url[1:].lower() not in file_anchors[rel]:
                        errors.append(f"{rel}:L{i}: broken internal anchor {url}")
                elif url.startswith("http://"):
                    # Allow explicit example.com only inside CONTRIBUTING/docs if any
                    errors.append(f"{rel}:L{i}: non-HTTPS URL {url}")
                elif url.startswith("https://"):
                    if "(" in url:
                        errors.append(f"{rel}:L{i}: unescaped '(' in URL {url}")
                    if "chrome.google.com/webstore/" in url:
                        errors.append(f"{rel}:L{i}: legacy Chrome Web Store URL {url}")
                    if TRACKING_RE.search(url):
                        errors.append(f"{rel}:L{i}: tracking parameter in URL {url}")
                    if is_category and re.match(r"^\s*[-*+]\s+\[", line):
                        url_locations[url].append(f"{rel}:L{i} ({text})")
                elif url.startswith("mailto:"):
                    continue
                else:
                    target, _, anchor = url.partition("#")
                    # Strip query strings when checking local files (e.g. ?view=collections)
                    target_no_q = target.split("?", 1)[0]
                    if not target_no_q:
                        continue
                    target_rel = os.path.normpath(os.path.join(base_dir, target_no_q))
                    target_abs = os.path.join(ROOT, target_rel)
                    if target_rel in file_anchors:
                        if anchor and anchor.lower() not in file_anchors[target_rel]:
                            errors.append(f"{rel}:L{i}: broken cross-file anchor {url}")
                    elif not os.path.exists(target_abs):
                        errors.append(f"{rel}:L{i}: broken relative file link {url}")

    # Report exact duplicate URLs across categories/*.md
    duplicates = {u: locs for u, locs in url_locations.items() if len(locs) > 1}
    if duplicates:
        for u, locs in sorted(duplicates.items()):
            errors.append(f"duplicate URL {u} -> {', '.join(locs)}")

    if errors:
        print(f"FAIL: found {len(errors)} validation issue(s):")
        for e in errors[:50]:
            print(f" - {e}")
        sys.exit(1)

    print(f"PASS: validated {len(md_files)} markdown file(s), 0 errors, 0 exact duplicates.")

    # Verify README and hero SVG stats match categories/*.md
    res = subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "sync_stats.py"), "--check"],
        cwd=ROOT,
    )
    if res.returncode != 0:
        sys.exit(res.returncode)


if __name__ == "__main__":
    main()
