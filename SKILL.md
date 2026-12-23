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
   Accept plain city names — the wrapper normalizes aliases and handles the known
   logged-out slug gaps. Completion criterion: you know what to search for, or you
   have asked the user for the missing keyword/URL (never guess a keyword).

2. **Run the search** from the user's current working directory:
   ```bash
   python3 <skill-dir>/scripts/fb_search.py --query "<keyword>" --location "<location>" --max-results 50
   ```
   For a browser-copied Marketplace URL, use `--url "<url>"` instead of
   `--query`/`--location`. For any flag not listed here, append `-- <scraper-flags>`
   (see `references/cli.md`). Completion criterion: the command exits and prints
   `STATUS`, `RESULTS`, `OUTPUT` and `EXIT`.

3. **Report the findings**: relay the `RESULTS` lines (title, price, location, URL)
   plus `STATUS` and the output path. On `EXIT` 3–6, relay the matching note from
   `references/troubleshooting.md` instead of presenting partial or empty results as
   a complete answer. Completion criterion: the user has the relevant listings and
   knows the run status and where the full JSON/CSV + `.meta.json` sidecar are saved.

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
- Haifa has no working logged-out Marketplace slug (Facebook redirects it outside
  Israel); the wrapper falls back to `telaviv` and says so. For exact Haifa coverage,
  ask the user to copy a Haifa search URL from their logged-in browser and pass `--url`.

## Reference

- `references/cli.md` — every flag, output columns, diff mode, filters, proxy/API modes.
- `references/troubleshooting.md` — exit codes, blocked/empty/partial runs, slug issues, rate limits.
- `references/engines.md` — the three browser engines, venv layout, remote/CDP/API modes.
- `scraper/README.upstream.md` — full upstream documentation for the vendored scraper.
