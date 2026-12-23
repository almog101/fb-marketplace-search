# fb-marketplace-search

A self-contained, user-invoked agent skill (`/fb-marketplace-search`) for searching
Facebook Marketplace logged out. Vendors the MIT-licensed
[2scraper/facebook-marketplace-scraper](https://github.com/2scraper/facebook-marketplace-scraper)
Python modules; the entry point creates its own Python virtualenv, installs the
requirements and browser binary on first use, runs the search, and prints a compact
summary alongside the full JSON/CSV output.

## Install as a skill

```bash
cp -r . ~/.agents/skills/fb-marketplace-search
# then invoke /fb-marketplace-search in your agent
```

## Direct use

```bash
python3 scripts/fb_search.py --query carhart --location telaviv --max-results 50
python3 scripts/fb_search.py --query carhart --location Haifa   # exact, via numeric location ID
python3 scripts/fb_search.py --url "<browser-copied Marketplace search URL>"
python3 scripts/fb_search.py --setup-only                      # pre-install venv + Chromium
python3 scripts/fb_search.py --diff monday.json tuesday.json
```

Results land in `facebook_marketplace.json` (+ `.meta.json`) in the current working
directory by default. See `references/cli.md`, `references/troubleshooting.md` and
`references/engines.md`. Attribution in `ATTRIBUTION.md`.
