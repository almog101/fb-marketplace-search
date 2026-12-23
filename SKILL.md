---
name: fb-marketplace-search
description: Search Facebook Marketplace listings (logged out) with automatic venv/browser setup and compact results. Invoke with /fb-marketplace-search.
disable-model-invocation: true
---

# Facebook Marketplace search

Self-contained wrapper around the vendored 2scraper Facebook Marketplace scraper.
It creates its own Python virtualenv, installs requirements and the browser binary
on first use, runs the search, and prints a compact result table.

## Steps

1. **Collect the request from the user's prompt**: keyword (or category), location,
   optional filters (price, sort, age, listing count, `--details`), and output path.
   Accept country and city names: the wrapper maps `Tel Aviv-Yafo`/`Tel Aviv`,
   `Jerusalem`, `NYC`/`LA` to their slugs and `Haifa`/`חיפה` to Haifa's numeric
   Marketplace location ID (exact coverage). Other Israeli place names (`Israel`,
   `Netanya`, `Beit Shemesh`, …) fall back to `telaviv`/`jerusalem` and print a
   `NOTE:` saying so. Any other
   free-form name Facebook has no logged-out slug for (including a city like
   `Ramat Gan` or a made-up name) is rejected with `EXIT: 2` — Facebook would
   otherwise silently serve a US feed with exit 0. For a location the wrapper
   does not know, ask the user to paste a Marketplace search URL from their
   logged-in browser and use `--url`. Completion criterion: you know what to
   search for, or you have asked the user for the missing keyword/URL (never
   guess a keyword).

2. **Run the search** from the user's current working directory:
   ```bash
   python3 <skill-dir>/scripts/fb_search.py --query "<keyword>" --location "<location>" --max-results 50
   ```
   For a browser-copied Marketplace URL, use `--url "<url>"` instead of
   `--query`/`--location`. For any flag not listed here, append `-- <scraper-flags>`
   (see `references/cli.md`). Completion criterion: the command exits and prints
   `STATUS`, `RESULTS`, `OUTPUT` and `EXIT`.

3. **Report the findings**: check `STATUS` and `EXIT` before relaying `RESULTS`.
   - `STATUS: wrong_region` / `EXIT: 7` means Facebook ignored the location and
     returned listings from another country; the wrapper discarded those rows.
     Do **not** present them as results. Tell the user which slug was used
     (`telaviv` / `jerusalem`) or ask them to paste a Marketplace search URL from
     their logged-in browser for `--url`.
   - On `EXIT` 2–6, relay the matching note from `references/troubleshooting.md`
     instead of presenting partial or empty results as a complete answer. When a
     run fails or finds nothing, the wrapper prints `STATUS: no new results
     written` and `RESULTS: none`; any older output file left in the working
     directory is from a previous run, not this search — never present it as
     current results.
   - On `EXIT: 0`, relay the `RESULTS` lines (title, price, location, URL), any
     `NOTE:` about a substituted location, and the output path.
   Completion criterion: the user has the relevant listings (or knows why none
   could be fetched) and where the full JSON/CSV + `.meta.json` sidecar are saved.

4. **Curate before answering when the user asked for a specific thing** (a
   model, "the 5 cheapest", road bikes, not accessories). Keyword search on
   Marketplace returns accessories, games, related items and "wanted" ads, and
   FAQ/parts listings are often priced `₪0`/`₪1` ("message for price").
   - Pick the rows that actually match the request instead of relaying the first
     N rows verbatim; say how many listings matched and how many were skipped.
   - `--sort price_ascend` puts those `₪0`/`₪1` placeholders first — add a
     realistic `--min-price` or sort by newest and pick the cheapest real rows.
   - If the result is thin or noisy, run one or two more keyword variants
     (for Israel, both English and Hebrew; raise `--max-results` or use
     `--details` when condition/description matters) and merge before choosing.
   - For a country-wide "in Israel" request, one city feed only covers its own
     metro area. Search the main feeds as well — `telaviv`, `jerusalem`,
     `haifa`, `beersheba`, `netanya`, `ashdod`, `petah-tikva`, plus the other
     verified slugs in `references/cli.md` — into separate `--out` files, then
     merge by `listing_id` and dedupe before ranking. Let the user know the
     search was widened across cities.
   - Never invent a price/condition/URL; link each listing's `product_url`
     exactly as returned.

## Defaults and guardrails

- Default `--max-results 50` (pagination costs ~3 s per 24 listings; Facebook
  rate-limits around ~600 per search from one IP).
- Default output: `facebook_marketplace.json` and `facebook_marketplace.json.meta.json`
  in the user's current working directory (`--out`, `--format csv` to change).
- Default backend: Playwright. Puppeteer/Selenium are available with `--backend`
  and get their own venvs; the user does not need to choose (see `references/engines.md`).
- Logged-out reading only: no login, cookies or keys are required. Credentials
  belong in environment variables or a `.env` in the working directory, never in
  command-line arguments.
- Country-level `Israel` and cities without a logged-out slug have no Marketplace
  slug; Facebook redirects them outside Israel. The wrapper maps them to
  `telaviv`/`jerusalem` with a `NOTE:`, and uses exit `7` (`STATUS: wrong_region`)
  if returned rows still do not match Israel. `Haifa` works exactly via its numeric
  location ID `110619208966868`. For exact coverage of any other city, ask the
  user to choose it in their browser and copy the search URL (which carries the
  numeric location ID), then pass `--url`.

## Reference

- `references/cli.md` — every flag, output columns, diff mode, filters, proxy/API modes.
- `references/troubleshooting.md` — exit codes, blocked/empty/partial runs, slug issues, rate limits.
- `references/engines.md` — the three browser engines, venv layout, remote/CDP/API modes.
- `scraper/README.upstream.md` — full upstream documentation for the vendored scraper.
