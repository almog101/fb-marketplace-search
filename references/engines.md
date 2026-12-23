# Engines, venvs and setup

The skill is self-contained: all scraper Python modules are vendored in `scraper/`.
`scripts/fb_search.py` creates a virtualenv under the skill directory on first use,
installs from the vendored requirements file, installs the browser where needed,
and writes a `.fbms-ready` sentinel keyed to a hash of the requirements. Later runs
reuse the environment; delete the venv or sentinel to force reinstall.

| Backend | Venv | Requirements | Browser setup |
|---|---|---|---|
| `playwright` (default, `auto`) | `<skill-dir>/.venv` | `scraper/requirements-playwright.txt` | `python -m playwright install chromium` |
| `puppeteer` | `<skill-dir>/.venv-puppeteer` | `scraper/requirements-puppeteer.txt` | `pyppeteer` downloads Chromium on first launch |
| `selenium` | `<skill-dir>/.venv-selenium` | `scraper/requirements-selenium.txt` | Selenium Manager fetches chromedriver; needs Chrome/Chromium installed on PATH (or `CHROMEDRIVER_PATH`) |

Separate venvs avoid upstream dependency resolver collisions between engines.
The user never needs to pick a backend: `auto` uses Playwright, the primary engine.

Remote/browserless modes (all run through the default Playwright venv via `--`):
- `-- --scraper-api` (needs `TWOCAPTCHA_KEY`; may be redirected to a login page
  unless combined with `FACEBOOK_CDP_ENDPOINT`).
- `-- --cdp-endpoint <url>` (2Captcha Scraping Browser API / any CDP endpoint).
- `-- --fingerprint` with optional `--fp-tags`, `--fp-country`.

All engines share `scraper/page_flow.py`, `listing_parser.py` and `output_writer.py`,
so triage, output columns and exit codes are identical across backends.
