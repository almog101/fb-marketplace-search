# CLI reference

Entry point: `python3 <skill-dir>/scripts/fb_search.py [options] [-- <extra scraper flags>]`

## Wrapper options

| Flag | Meaning |
|---|---|
| `--query` | Keyword to search (needs `--location`) |
| `--location` | Marketplace slug, numeric ID, or place name. Verified logged-out Israeli slugs (2026-12-23): `telaviv`, `jerusalem`, `netanya`, `beersheba`, `ashdod`, `petah-tikva`, `kfar-saba`, `rehovot`, `modiin`, `tiberias`, `eilat`, `ramla`, `lod`, `raanana`, `kiryat-gat`, `dimona`, `afula`, `nahariya`; `Haifa`/`חיפה` map to the numeric location ID `110619208966868` (exact Haifa). Aliases accept English and Hebrew names (`Tel Aviv-Yafo`, `Beer Sheva`, `פתח תקווה`, ...). Cities with no logged-out slug fall back with a `NOTE:`: `Israel`/`ישראל`, `Herzliya`, `Bat Yam`, `Rishon LeZion`, `Krayot`, `נשר` → `telaviv`; `Beit Shemesh` → `jerusalem`; `NYC` → `nyc`; `LA` → `la`. Any other name exits `2` instead of silently fetching a US feed; use a numeric location ID (from a browser URL) or `--url` |
| `--category` | Browse a category instead of a keyword, e.g. `vehicles`, `electronics` (needs `--location`) |
| `--url` / `--urls-file` | Browser-copied Marketplace URL(s); overrides `--location` and conflicts with `--query`/`--category` |
| `--max-results N` | Cap total listings (default `50`); paginates past the 24 embedded on the page |
| `--details` | Also open each listing's own page: description, condition, category, all photos, currency (one extra page load per listing) |
| `--min-price`, `--max-price` | Price range in the location's currency |
| `--sort` | `best_match`, `price_ascend`, `price_descend`, `creation_time_descend`, `distance_ascend` |
| `--days-since-listed` | `1`, `7`, or `30` |
| `--format` | `json` (default) or `csv` |
| `--out` | Output path (default: `facebook_marketplace.<format>` in the user's cwd) |
| `--backend` | `auto` (Playwright), `playwright`, `puppeteer`, `selenium` |
| `--diff OLD NEW` | Compare two saved runs (price drops, sold listings) instead of searching |
| `--setup-only` | Create the venv and install requirements/browser, then exit |
| `--extra ...` / `-- ...` | Any vendored scraper flag, e.g. `-- --proxy http://... --headful --dump-html` |

## Common examples

```bash
# basic keyword search
python3 <skill-dir>/scripts/fb_search.py --query carhart --location telaviv

# Haifa (exact, via numeric location ID)
python3 <skill-dir>/scripts/fb_search.py --query carhart --location Haifa

# Country-level Israel has no logged-out slug; wrapper uses telaviv and says so
python3 <skill-dir>/scripts/fb_search.py --query carhart --location Israel

# Other Israeli cities with verified slugs work directly
python3 <skill-dir>/scripts/fb_search.py --query "standing desk" --location netanya --out netanya.json
python3 <skill-dir>/scripts/fb_search.py --query "standing desk" --location beersheba --out beersheba.json

# exact browser URL (required for locations without a logged-out slug)
python3 <skill-dir>/scripts/fb_search.py --url "https://www.facebook.com/marketplace/<slug>/search/?query=carhart"

# richer rows + CSV + higher cap
python3 <skill-dir>/scripts/fb_search.py --query "standing desk" --location nyc \
    --details --max-results 100 --format csv --out desk.csv

# site filters (for a city with no known alias, pass a browser-copied search URL)
python3 <skill-dir>/scripts/fb_search.py --query sofa --location nyc \
    --min-price 50 --max-price 300 --sort creation_time_descend --days-since-listed 7

# compare two runs
python3 <skill-dir>/scripts/fb_search.py --diff monday.json tuesday.json
```

## Output columns

Each row has: `sku`, `source`, `category`, `title`, `brand` (always empty), `price`,
`currency`, `price_source`, `product_url`, `image_url`, `scraped_at`, `listing_id`,
`price_text`, `original_price`, `city`, `state`, `location_text`, `listed_at`,
`is_sold`, `is_pending`, `status`, `category_id`, `subtitle`, `delivery_types_json`,
`search_url`, `position`. With `--details`, also `description`, `category_name`,
`category_slug`, `condition`, `attributes_json`, `photo_urls_json`, `shipping_offered`.
A `<out>.meta.json` sidecar records `status`, `stop_reason`, per-page results,
`capped`, `product_count`, and hashes.

Seller fields are intentionally never collected.

## Credentials and proxy modes

No login, cookies or API key are needed for a normal logged-out run. For blocked
datacenter IPs, set `FACEBOOK_PROXY` in the environment or a `.env` in the working
directory, or pass `-- --proxy ...` / `-- --proxy-file ...`. Optional modes:
`TWOCAPTCHA_KEY` + `-- --scraper-api`, `FACEBOOK_CDP_ENDPOINT` + `-- --cdp-endpoint`,
`-- --fingerprint`, `-- --proxy-budget-mb N`. Never print secret values.
