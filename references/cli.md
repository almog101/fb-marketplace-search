# CLI reference

Entry point: `python3 <skill-dir>/scripts/fb_search.py [options] [-- <extra scraper flags>]`

## Wrapper options

| Flag | Meaning |
|---|---|
| `--query` | Keyword to search (needs `--location`) |
| `--location` | Marketplace slug, numeric ID, or place name. Logged-out Israeli slugs that work: `telaviv`, `jerusalem`. Country/city aliases are mapped with a `NOTE:` (`Israel`, `Haifa`, `חיפה`, `Netanya` → `telaviv`; `Beit Shemesh` → `jerusalem`; `Tel Aviv-Yafo` → `telaviv`; `NYC` → `nyc`; `LA` → `la`). Unmapped free-form names exit `2` instead of silently fetching a wrong-country feed |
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

# Israel / Haifa-area search (no logged-out slug; wrapper uses telaviv and says so)
python3 <skill-dir>/scripts/fb_search.py --query carhart --location Israel
python3 <skill-dir>/scripts/fb_search.py --query carhart --location Haifa

# exact browser URL (required for locations without a logged-out slug)
python3 <skill-dir>/scripts/fb_search.py --url "https://www.facebook.com/marketplace/<slug>/search/?query=carhart"

# richer rows + CSV + higher cap
python3 <skill-dir>/scripts/fb_search.py --query "standing desk" --location nyc \
    --details --max-results 100 --format csv --out desk.csv

# site filters
python3 <skill-dir>/scripts/fb_search.py --query sofa --location london \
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
