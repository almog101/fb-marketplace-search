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
  (`facebook.com/marketplace/<slug>/`). Neither the country `Israel` nor `haifa`
  has a logged-out slug — Facebook redirects both to a generic feed and returns
  US/CA listings with `$` prices. The wrapper maps country/city aliases
  (`Israel`, `Haifa`/`חיפה`, `Netanya`, `Beit Shemesh`, …) to `telaviv` or
  `jerusalem` with a `NOTE:`, rejects unmapped free-form names with `EXIT: 2`,
  and sets `STATUS: wrong_region` / `EXIT: 7` (discarding the rows) if the
  returned rows contain no Israeli locations. For an exact city, ask the user to
  open Marketplace in their browser, choose the location, and paste the resulting
  search URL into `--url`.
- **`This content isn't available right now` on an item URL**: either the listing
  was removed/sold, or the ID is invalid. Always copy `product_url` verbatim from
  the JSON output rather than typing or reconstructing IDs.
- **Rate limit**: pagination stops around ~25 next-page requests (~600 listings)
  per search/address. Narrow the search with filters, use `--max-results`, or
  rotate proxies (`-- --proxy-file`).
- **Empty combination**: `--sort price_ascend|price_descend` together with
  `--days-since-listed` has returned "No listings found" in live tests; use
  `creation_time_descend` or drop the price sort.
- **Missing browser libraries on Linux**: `playwright install chromium` installs
  the browser but not always OS libraries; if launch fails with missing shared
  libraries, run `python3 <skill-dir>/.venv/bin/python -m playwright install-deps chromium`
  (needs sudo) or use `-- --cdp-endpoint`.
- **Never overwrite good data silently**: a run with zero rows does not replace
  the previous output file unless `-- --allow-empty` is set.
