# One Nomad — Design System (`DESIGN.md`)

A **Swiss Curated v2** editorial directory design system built for instant scanning and zero visual clutter. Used across the GitHub Pages web app, social preview cards, and repository hero banners.

## 1. Visual Theme & Atmosphere
High-contrast, calm, and unmistakably Swiss minimalist. **One Nomad** indexes 3,590+ websites, apps, tools, and brands—chrome recedes behind hairline rules, crisp typography, and subtle teal accents so links remain effortless to scan.

## 2. Color Palette & Roles (`Swiss Curated v2`)

### Light Mode
- **Canvas** (`#FAFAFA`) — OG/editorial backdrop and light surface ground.
- **Primary Background** (`#FFFFFF`) — Page background and elevated card surfaces.
- **Surface** (`#F4F4F5`) / **Surface 2** (`#EAEAEF`) — Filter pills, search inputs, and subtle containers.
- **Primary Ink** (`#0A0A0A`) — Headings, titles, and inverted primary buttons.
- **Muted Ink** (`#64646D`) — Descriptions, domain labels, and metadata.
- **Hairline Rule** (`#E5E5EA`) / **Strong Rule** (`#D1D1D8`) — 1px borders and dividers.
- **Accent Teal** (`#0F766E`) — Active highlights, focus rings, and interactive callouts.
- **Accent Soft** (`#CCFBF1`) — Tinted badge and chip backgrounds.
- **Saved Rose** (`#BE123C`) / **Saved Soft** (`#FFE4E6`) — Bookmark/saved indicator states.

### Dark Mode
- **Primary Background** (`#0A0A0A`) — Deep obsidian canvas.
- **Surface** (`#141416`) / **Surface 2** (`#1E1E22`) — Card surfaces, inputs, and secondary pills.
- **Primary Ink** (`#FAFAFA`) — Headings, titles, and high-contrast text.
- **Muted Ink** (`#9B9BA6`) — Descriptions, domains, and secondary labels.
- **Hairline Rule** (`#242429`) / **Strong Rule** (`#35353C`) — 1px borders and dividers.
- **Accent Teal** (`#2DD4BF`) / **Accent Soft** (`rgba(45, 212, 191, 0.14)`) — Dark-mode interactive accent.
- **Saved Rose** (`#FB7185`) / **Saved Soft** (`rgba(251, 113, 133, 0.16)`) — Bookmark states.

> Implementation uses native CSS `light-dark()` tokens in `scripts/build_site.py`, respecting both OS preference and explicit user toggle (`meta[name="color-scheme"]`).

## 3. Typography Rules
- **Display & Body:** `Inter`, `-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif` — tight display tracking (`-0.045em` to `-0.03em`), weights `400 / 500 / 600 / 700`.
- **Metadata / Counts / Shortcuts:** `JetBrains Mono`, `ui-monospace, SFMono-Regular, Menlo, monospace` — tabular numerals for entry counts, domain labels, and keyboard shortcut hints (`⌘K`, `/`, `R`).

## 4. Brand Mark & Visual Assets
- **Favicon Mark (`site/favicon.svg` & `site/favicon.ico`):** Circular `#0A0A0A` badge enclosing a white compass ring (`#FFFFFF`, `stroke-width: 3.5`) with a centered teal dot (`#14B8A6`).
- **Social Card (`site/og-image.png` / `assets/og-image.png`):** Crisp `1200×630` PNG rendered from `site/og-image.svg` using the `#FAFAFA` grid ground, white framed card, brand mark, Inter headline, and live JetBrains Mono count pills for reliable rendering across Slack, Discord, X, LinkedIn, and iMessage.
- **Live App Previews (`assets/preview-light.png` & `assets/preview-dark.png`):** `1280×720` Retina screenshots rendered with Playwright and embedded in `README.md` via `<picture>`.
- **README Hero Banners (`assets/hero-light.svg` & `assets/hero-dark.svg`):** Theme-aware SVG banners kept automatically in sync by `scripts/sync_stats.py`.

## 5. Layout Principles & Anti-Patterns
- **Hairline borders over heavy shadows** for clean card separation.
- **Pill-shaped controls** (`9999px`) for search, navigation, and topic filters.
- **Instant local filtering** with zero backend calls, zero trackers, and offline PWA caching via `sw.js`.
- **Avoid:** Purple gradients, noisy animations, stale hardcoded counts, or unescaped tracking parameters in curated URLs.
