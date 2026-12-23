# Troubleshooting

## Exit codes

| Exit | Meaning | What to tell the user |
|---|---|---|
| `0` | Complete | Report `RESULTS` and the output path |
| `1` | Scraper crashed | Check stderr; `-- --dump-html` saves page HTML for diagnosis |
| `2` | Bad usage | Fix flags; note `--url` conflicts with `--query`/`--category` |
| `3` | Blocked (login page / 401 / 403 / 429) | Datacenter IPs are commonly refused; use a home connection or set `FACEBOOK_PROXY` |
| `4` | Empty (no listings / removed listing) | Try a broader keyword or different location; `-- --allow-empty` writes an empty file if needed |
| `5` | Nothing could be read | Proxy pre-check/budget/fetch/API error; check proxy or network |
| `6` | Partial (rows written) | Report the rows as partial and state `stop_reason` (e.g. `rate_limited`, `capped`, `proxy_budget_exceeded`) |
| `7` | Wrong region (wrapper guard, `STATUS: wrong_region`) | Facebook ignored the location and returned listings from another country; the rows were discarded. Ask for a supported slug (`telaviv`, `jerusalem`), a numeric ID, or a browser `--url` |

## Common pitfalls

- **Wrong location / US results for an Israeli city or country**: Facebook
  Marketplace location slugs are literal path segments
  (`facebook.com/marketplace/<slug>/` or `/marketplace/<numeric-id>/`). The
  country `Israel` has no logged-out slug — Facebook redirects it to a generic
  feed and returns US/CA listings with `$` prices. The wrapper maps country/city
  aliases (`Israel`, `Netanya`, `Beit Shemesh`, …) to `telaviv` or `jerusalem`
  with a `NOTE:`, maps `Haifa`/`חיפה` to Haifa's numeric location ID
  `110619208966868` (exact coverage), rejects unknown free-form names with
  `EXIT: 2`, and sets `STATUS: wrong_region` / `EXIT: 7` (discarding the rows) if
  the returned rows contain no Israeli locations. For any other exact city, ask
  the user to open Marketplace in their browser, choose the location, and paste
  the resulting search URL (it carries the numeric location ID) into `--url`.
- **`This content isn't available right now` on an item URL**: either the listing
  was removed/sold, or the ID is invalid. Always copy `product_url` verbatim from
  the JSON output rather than typing or reconstructing IDs.
- **Rate limit**: pagination stops around ~25 next-page requests (~600 listings)
  per search/address. Narrow the search with filters, use `--max-results`, or
  rotate proxies (`-- --proxy-file`).
- **Empty combination**: `--sort price_ascend|price_descend` together with
  `--days-since-listed` has returned "No listings found" in live tests; use
  `creation_time_descend` or drop the price sort.
- **`price_ascend` floods the top with ₪0 / ₪1 placeholders**: listings that
  say "message for price" (or are free/wanted ads) are priced `0`/`1` by
  Facebook, so `--sort price_ascend` puts dozens of them first and hides real
  items. Combine it with a realistic `--min-price` (e.g. `--min-price 100`),
  or sort differently and filter, and check `price_text` before relaying rows.
- **Missing browser libraries on Linux**: `playwright install chromium` installs
  the browser but not always OS libraries; if launch fails with missing shared
  libraries, run `python3 <skill-dir>/.venv/bin/python -m playwright install-deps chromium`
  (needs sudo) or use `-- --cdp-endpoint`.
- **Never overwrite good data silently**: a run with zero rows does not replace
  the previous output file unless `-- --allow-empty` is set. When this happens the
  wrapper prints `STATUS: no new results written` and `RESULTS: none`; do not
  present the older file in the working directory as this run's results.
- **Unknown location names exit `2`**: Facebook serves a generic US feed with exit
  `0` for unknown slugs, so the wrapper only accepts mapped aliases, `telaviv`,
  `jerusalem`, numeric location IDs, or `--url`. Never bypass this by guessing a
  slug; use `--url` with a browser-copied Marketplace search URL.
