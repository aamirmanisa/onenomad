# One Nomad — Design System (`DESIGN.md`)

An editorial directory design system inspired by print field guides and fast developer tools. Used across the GitHub README, SVG hero banners, and the searchable GitHub Pages site.

## 1. Visual Theme & Atmosphere
Calm, scannable, and high-signal. **One Nomad** indexes 3,600+ websites, apps, tools, and brands—the interface must disappear behind the links while feeling intentionally crafted, never generic or cluttered.

## 2. Color Palette & Roles

### Light Mode
- **Warm Paper** (`#F7F6F2`) — Page canvas background, reducing glare compared to stark white.
- **Crisp White** (`#FFFFFF`) — Elevated entry cards, search input, and table surfaces.
- **Deep Ink Slate** (`#0F172A`) — Primary headings, link titles, and active controls.
- **Muted Slate** (`#475569`) — Entry descriptions, metadata, and secondary captions.
- **Hairline Rule** (`#E2E8F0`) — 1px card borders, section dividers, and table rules.
- **Field Teal** (`#0F766E`) — Primary accent for active filter pills, focus rings, and key highlights.
- **Mist Teal** (`#CCFBF1`) — Subtle tinted background for active category badges.

### Dark Mode
- **Midnight Slate** (`#0B1120`) — Page canvas background.
- **Elevated Navy** (`#111827`) — Card and input surfaces.
- **Chalk Ink** (`#F1F5F9`) — Primary headings and link titles.
- **Silver Slate** (`#94A3B8`) — Descriptions and metadata.
- **Subtle Slate Rule** (`#1E293B`) — Hairline borders and dividers.
- **Bright Teal** (`#2DD4BF`) — Primary interactive accent in dark mode.

## 3. Typography Rules
- **Display & Headings:** Clean geometric system sans (`-apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif`), tight tracking (`-0.025em`), bold weight (`700`).
- **Body & Descriptions:** Same sans family at `14px–15px`, line-height `1.5`, weight `400`.
- **Metadata / Counts / Shortcuts:** Tabular monospace (`ui-monospace, SFMono-Regular, Menlo, monospace`) for entry counts, domain labels, and keyboard hints (`/`).

## 4. Component Stylings
- **Cards:** Gently rounded corners (`12px`), 1px hairline border, subtle hover border shift to the teal accent—no heavy drop shadows.
- **Pills & Filters:** Pill-shaped (`9999px`), compact padding, instant visual feedback when active.
- **Search Bar:** Prominent sticky top input with `/` keyboard shortcut badge and live result count.
- **SVG Hero Banners:** Dual light/dark variants (`assets/hero-light.svg`, `assets/hero-dark.svg`) rendered with `<picture>` so GitHub displays the matching theme automatically.

## 5. Layout Principles & Anti-Patterns
- **8px spacing rhythm** across gaps, padding, and section margins.
- **Single-column max width (`1120px`)** for comfortable scanning.
- **Avoid:** Generic purple gradients, noisy animated backgrounds, unverified vanity badges, heavy shadows, or multi-sentence card clutter.
