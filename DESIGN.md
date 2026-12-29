# One Nomad design guide

The directory pairs a violet accent (#653DC7) with high-contrast typography and four illustrated shortcuts. Each poster links to an existing category. Topic guides and the alphabetical index in the README use the same Markdown sources as the site.

## Finding entries

The desktop sidebar shows topic totals. At 900 px and below, the sidebar becomes a native selector. Category and subsection filters are available under Filters. At 720 px and below, cards stack and the navigation splits into two rows.

**Save search** stores the current query parameters in this browser. Removing a saved search leaves starred entries intact. **Copy view link** includes the search and filters in the URL. Share it only when the query is suitable for sharing. Shuffle changes the current order temporarily. Starred entries stay local and have their own JSON export.

## Maintaining the design

Edit [layout.html](assets/layout.html) for page structure, [directory.css](assets/directory.css) for styling and [directory.js](assets/directory.js) for interaction. The [builder](scripts/build_site.py) embeds these assets in the static page and includes all three in the offline cache version. Keep the README banners legible in both themes.

Run these checks from the repository root.

```sh
python3 scripts/sync_stats.py --check
python3 scripts/validate.py
python3 scripts/build_site.py
python3 -m http.server 8000 --directory site
```

Try a saved search after reloading, switch between list and cards, open an entry, and check the empty state. Test with a keyboard, reduced motion and both color schemes.
