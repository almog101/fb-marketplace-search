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
   Accept country and city names: the wrapper maps `Israel`, `Haifa`, `Tel Aviv-Yafo`
   and other Israeli place names to the working logged-out slugs (`telaviv`,
   `jerusalem`) and prints a `NOTE:` when it substitutes a location. Unsupported
   free-form names are rejected with `EXIT: 2` rather than silently returning
   listings from another country. Completion criterion: you know what to search
   for, or you have asked the user for the missing keyword/URL (never guess a keyword).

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
     instead of presenting partial or empty results as a complete answer.
   - On `EXIT: 0`, relay the `RESULTS` lines (title, price, location, URL), any
     `NOTE:` about a substituted location, and the output path.
   Completion criterion: the user has the relevant listings (or knows why none
   could be fetched) and where the full JSON/CSV + `.meta.json` sidecar are saved.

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
- Country-level `Israel` and cities without a logged-out slug (including Haifa)
  have no Marketplace slug; Facebook redirects them outside Israel. The wrapper
  maps them to `telaviv`/`jerusalem` with a `NOTE:`, and uses exit `7`
  (`STATUS: wrong_region`) if returned rows still do not match Israel. For exact
  city coverage, ask the user to copy a search URL from their logged-in browser
  and pass `--url`.

## Reference

- `references/cli.md` — every flag, output columns, diff mode, filters, proxy/API modes.
- `references/troubleshooting.md` — exit codes, blocked/empty/partial runs, slug issues, rate limits.
- `references/engines.md` — the three browser engines, venv layout, remote/CDP/API modes.
- `scraper/README.upstream.md` — full upstream documentation for the vendored scraper.
