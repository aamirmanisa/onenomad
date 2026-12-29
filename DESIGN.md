# One Nomad design guide

The directory pairs cobalt (#202CAA) with lime (#DBFF6C), a wireframe globe and bold sans-serif titles. Each card groups a site’s initials and actions in a tinted strip. The README starts with common tasks and keeps a collapsible index for each topic. Category files remain the source of the listings.

## Finding entries

The search box filters as visitors type. Desktop readers can scan the full index beside the results. At 960 px and below, a native selector replaces the index. At 760 px and below, cards stack and the navigation splits into two rows. Keep actions visible on touchscreens and reachable with a keyboard.

**Save search** stores the current query parameters in this browser. Removing a saved search leaves starred entries intact. **Copy view link** includes the search and filters in the URL. Share it only when the query is suitable for sharing. Shuffle changes the current order temporarily. Starred entries stay local and have their own JSON export.

## Maintaining the design

Edit [directory.css](assets/directory.css) for the layout and [build_site.py](scripts/build_site.py) for markup and behavior. The builder inlines the stylesheet and includes it in the offline cache version. Keep the light and dark README illustrations in sync with the site. Review the banner at narrow widths and check that long titles wrap.

Run these checks from the repository root.

```sh
python3 scripts/sync_stats.py --check
python3 scripts/validate.py
python3 scripts/build_site.py
python3 -m http.server 8000 --directory site
```

Try a saved search after reloading, switch between list and cards, open an entry, and check the empty state. Test with a keyboard, reduced motion and both color schemes.
