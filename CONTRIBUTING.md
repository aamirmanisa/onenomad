# Contributing to One Nomad

Thanks for contributing to **One Nomad**! This directory focuses on **websites, brands, apps, tools, and services**, organized into 9 topic guides under [`categories/`](README.md#browse-by-topic).

> Looking to submit a specific buy-it-for-life physical product or SKU instead? Please open a PR on the companion [Products](https://github.com/aamirmanisa/Products) repository.

## Where to Add an Entry

1. Open [`README.md`](README.md) to find the right topic file under `categories/`.
2. Add your entry to the matching `## Category` / `### Subsection` heading.

## Entry Format

Use a **single line** per entry with an em-dash (`—`) and a trailing period:

```markdown
- [Name](https://example.com/) — Concise one-sentence description.
```

## Guidelines

1. **Use HTTPS only** (`https://`). No `http://` links.
2. **Use canonical homepage or direct pages** — avoid search URLs, URL shorteners, or legacy domains (e.g., use `chromewebstore.google.com` instead of `chrome.google.com/webstore`).
3. **No tracking or session parameters** (`utm_*`, `ref=`, `fbclid=`, `gclid=`, `pli=1`, `usp=preview`).
4. **Percent-encode parentheses** in URLs (`(` → `%28`, `)` → `%29`) so Markdown links render cleanly.
5. **Avoid duplicates** — search across `categories/` for the name and domain before adding.
6. **Keep formatting clean** — no trailing whitespace and one entry per line.

## Automated Checks

Pull requests automatically run `.github/workflows/check-readme.yml` to validate all Markdown files, cross-file links, anchors, and formatting.
