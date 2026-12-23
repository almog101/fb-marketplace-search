#!/usr/bin/env python3
"""fb_search.py — self-contained setup + search entry point for /fb-marketplace-search.

Owns the venvs, installs Python requirements on first use, installs the
browser binary where needed, resolves location aliases, invokes the vendored
scraper, and prints a compact summary an agent can report directly.

Standard library only; Python 3.9+.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRAPER = ROOT / "scraper"
VENV_NAMES = {
    "playwright": ".venv",
    "puppeteer": ".venv-puppeteer",
    "selenium": ".venv-selenium",
}
REQUIREMENTS = {
    "playwright": "requirements-playwright.txt",
    "puppeteer": "requirements-puppeteer.txt",
    "selenium": "requirements-selenium.txt",
}
SCRAPER_SCRIPTS = {
    "playwright": "playwright_scraper.py",
    "puppeteer": "puppeteer_scraper.py",
    "selenium": "selenium_scraper.py",
}

# Logged-out Marketplace has no country-level or `haifa` slug: Facebook
# redirects them to a generic feed outside Israel. `telaviv` and `jerusalem`
# are the working Israeli feeds; the nearest one is used with an explicit note.
_TLV_FALLBACK = ("telaviv", "No logged-out Marketplace slug for this location; searched telaviv (nearest working Israeli feed). "
                           "For exact city coverage, copy a search URL from your browser and rerun with --url.")
_JLM_FALLBACK = ("jerusalem", "No logged-out Marketplace slug for this location; searched jerusalem (nearest working Israeli feed). "
                             "For exact city coverage, copy a search URL from your browser and rerun with --url.")
_HAIFA_FALLBACK = ("telaviv", "Haifa has no logged-out Marketplace slug; searched telaviv (nearest working Israeli feed) instead. "
                              "For exact Haifa coverage, copy a search URL from your browser and rerun with --url.")
LOCATION_ALIASES = {
    "israel": _TLV_FALLBACK,
    "ישראל": _TLV_FALLBACK,
    "haifa": _HAIFA_FALLBACK,
    "חיפה": _HAIFA_FALLBACK,
    "krayot": _TLV_FALLBACK,
    "נשר": _TLV_FALLBACK,
    "netanya": _TLV_FALLBACK,
    "נתניה": _TLV_FALLBACK,
    "herzliya": _TLV_FALLBACK,
    "הרצליה": _TLV_FALLBACK,
    "rishon lezion": _TLV_FALLBACK,
    "bat yam": _TLV_FALLBACK,
    "tel aviv": ("telaviv", None),
    "tel-aviv": ("telaviv", None),
    "tel aviv-yafo": ("telaviv", None),
    "tel-aviv-yafo": ("telaviv", None),
    "tlv": ("telaviv", None),
    "תל אביב": ("telaviv", None),
    "jerusalem": ("jerusalem", None),
    "ירושלים": ("jerusalem", None),
    "beit shemesh": _JLM_FALLBACK,
    "בית שמש": _JLM_FALLBACK,
    "new york": ("nyc", None),
    "nyc": ("nyc", None),
    "los angeles": ("la", None),
    "la": ("la", None),
}
ISRAELI_HINTS = (
    "israel", "tel aviv", "jerusalem", "haifa", "lod", "herzliya", "bat yam",
    "rishon", "hadera", "haderah", "petah", "rehovot", "netanya", "ashdod",
    "beer sheva", "ישראל", "חיפה", "תל אביב", "ירושלים", "רמלה", "פתח תקווה",
)
EXIT_WRONG_REGION = 7
EXIT_NOTES = {
    0: "Complete.",
    1: "Scraper crashed — check stderr or rerun with --extra --dump-html.",
    2: "Bad usage — check arguments.",
    3: "Blocked by Facebook (login page / 401 / 403 / 429). From a datacenter IP set FACEBOOK_PROXY or use a home connection.",
    4: "No listings found (empty search or removed listing).",
    5: "Nothing could be read (proxy pre-check, budget, fetch or API failure).",
    6: "Partial results written; see stop_reason (often rate_limited or capped).",
    EXIT_WRONG_REGION: "Wrong region returned (Facebook ignored the location); rows were discarded. "
                       "Use a supported slug (telaviv, jerusalem), a numeric location ID, or --url copied from your browser.",
}


class UsageError(Exception):
    """Bad input that should stop before any request is made."""


def log(msg: str) -> None:
    print(f"[fb-marketplace-search] {msg}", file=sys.stderr)


def req_hash(backend: str) -> str:
    files = [SCRAPER / REQUIREMENTS[backend], SCRAPER / "requirements.txt"]
    h = hashlib.sha256()
    for f in files:
        if f.exists():
            h.update(f.read_bytes())
    return h.hexdigest()[:16]


def venv_python(backend: str) -> Path:
    return ROOT / VENV_NAMES[backend] / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(cmd: list, *, cwd: Path | None = None, quiet: bool = False) -> subprocess.CompletedProcess:
    if not quiet:
        log("$ " + " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None)


def ensure_backend(backend: str) -> Path:
    """Create the venv and install requirements + browser on first use."""
    py = venv_python(backend)
    venv_dir = py.parent.parent
    sentinel = venv_dir / ".fbms-ready"
    needed = req_hash(backend)
    if py.exists() and sentinel.exists() and sentinel.read_text().strip() == needed:
        return py

    if not py.exists():
        log(f"Creating virtualenv {venv_dir}")
        r = run([sys.executable, "-m", "venv", venv_dir])
        if r.returncode != 0:
            raise RuntimeError(f"Failed to create venv {venv_dir}")

    log(f"Installing Python requirements for {backend}")
    r = run([py, "-m", "pip", "install", "--disable-pip-version-check", "-r", SCRAPER / REQUIREMENTS[backend]])
    if r.returncode != 0:
        raise RuntimeError(f"pip install failed for {backend}")

    if backend == "playwright":
        log("Installing Playwright Chromium (cached browser is reused)")
        r = run([py, "-m", "playwright", "install", "chromium"])
        if r.returncode != 0:
            raise RuntimeError("playwright install chromium failed")
    elif backend == "selenium":
        found = any(shutil_which(x) for x in ("google-chrome", "chromium", "chromium-browser"))
        if not found:
            log("Warning: no Chrome/Chromium binary found on PATH; Selenium Manager needs one")

    sentinel.write_text(needed + "\n")
    return py


def shutil_which(name: str) -> bool:
    from shutil import which
    return which(name) is not None


def pick_backend(requested: str) -> str:
    if requested != "auto":
        return requested
    # Playwright is the documented primary engine; all three are supported.
    return "playwright"


def resolve_location(location: str | None) -> tuple[str | None, str | None, bool]:
    """Map a user-facing location to a Marketplace slug/ID.

    Returns (slug, fallback_note, is_israel_target). Unknown free-form city or
    country names are rejected: Facebook silently ignores them and serves a
    default US feed, which would look like a successful run.
    """
    if not location:
        return None, None, False
    raw = location.strip()
    key = raw.lower()
    if key in LOCATION_ALIASES:
        slug, note = LOCATION_ALIASES[key]
        return slug, note, True
    # Strip common suffix noise while keeping slugs/IDs intact.
    stripped = re.sub(r",?\s*(israel|_region|region)$", "", key).strip()
    if stripped in LOCATION_ALIASES:
        slug, note = LOCATION_ALIASES[stripped]
        return slug, note, True
    if not stripped:  # bare "Israel" or ", Israel"
        return _TLV_FALLBACK[0], _TLV_FALLBACK[1], True
    if re.search(r"[\s\u0590-\u05ff]", raw):
        raise UsageError(
            f"Unsupported free-form location {raw!r}: Facebook has no logged-out slug for it and "
            "would silently return listings from another country. Use a known slug (telaviv, "
            "jerusalem, nyc, ...), a numeric Marketplace location ID, or --url copied from your browser."
        )
    return raw, None, key in ("telaviv", "jerusalem") or any(h in key for h in ISRAELI_HINTS)


def load_output(path: Path, fmt: str) -> list[dict]:
    if not path.exists():
        return []
    if fmt == "csv":
        with path.open(newline="", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return []
    return data if isinstance(data, list) else []


def print_summary(out_path: Path, meta_path: Path, fmt: str, location_note: str | None,
                  is_israel_target: bool, rows_limit: int = 25) -> bool:
    """Print the compact report; return True when the region guard trips."""
    if location_note:
        print(f"NOTE: {location_note}")

    rows = load_output(out_path, fmt)
    wrong_region = False
    if rows and is_israel_target:
        israeli = sum(1 for r in rows if any(h in str(r.get("location_text") or "").lower()
                                              for h in ISRAELI_HINTS))
        wrong_region = israeli == 0

    status_line = None
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            status = "wrong_region" if wrong_region else meta.get("status")
            status_line = (f"STATUS: {status} | stop_reason={meta.get('stop_reason')} | "
                           f"rows={meta.get('product_count')} | capped={meta.get('capped')}")
            if meta.get("failed_urls"):
                print(f"FAILED_URLS: {meta['failed_urls']}")
        except (ValueError, OSError):
            pass
    if status_line is None:
        status_line = "STATUS: wrong_region (no sidecar .meta.json)" if wrong_region else "STATUS: unknown (no sidecar .meta.json)"
    print(status_line)

    if wrong_region:
        print("WARNING: none of the returned listings are in Israel — Facebook ignored the location. "
              "Rows are discarded; use a supported slug (telaviv, jerusalem), a numeric location ID, "
              "or --url copied from your browser.")
        print(f"RESULTS: none ({len(rows)} wrong-region rows discarded; saved in {out_path.name})")
        return True

    if not rows:
        print("RESULTS: none")
    else:
        print(f"RESULTS: showing up to {min(len(rows), rows_limit)} of {len(rows)}")
        for i, row in enumerate(rows[:rows_limit], 1):
            title = str(row.get("title") or "").replace("\n", " ").strip()
            if len(title) > 90:
                title = title[:87] + "..."
            print(f"{i}. {title} | {row.get('price_text') or row.get('price')} | "
                  f"{row.get('location_text') or ''} | {row.get('product_url') or ''}")
    return False


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Search Facebook Marketplace using the bundled scraper (setup is automatic).")
    p.add_argument("--query", help="Keyword to search, e.g. carhart")
    p.add_argument("--location", help="Marketplace slug/id, or a city/country name (Israel, Haifa -> telaviv; Jerusalem -> jerusalem)")
    p.add_argument("--category", help="Browse a category instead of a keyword, e.g. vehicles")
    p.add_argument("--url", help="Marketplace search/category/listing URL copied from a browser")
    p.add_argument("--urls-file", help="File with one Marketplace URL per line")
    p.add_argument("--max-results", type=int, default=50, help="Listings to write (default: 50)")
    p.add_argument("--details", action="store_true", help="Also open each listing for description, condition, photos, currency")
    p.add_argument("--min-price", type=int)
    p.add_argument("--max-price", type=int)
    p.add_argument("--sort", choices=["best_match", "price_ascend", "price_descend", "creation_time_descend", "distance_ascend"])
    p.add_argument("--days-since-listed", type=int, choices=[1, 7, 30])
    p.add_argument("--format", choices=["json", "csv"], default="json")
    p.add_argument("--out", help="Output path (default: facebook_marketplace.<format> in the current directory)")
    p.add_argument("--backend", choices=["auto", "playwright", "puppeteer", "selenium"], default="auto",
                   help="Browser engine; auto picks playwright (default)")
    p.add_argument("--diff", nargs=2, metavar=("OLD", "NEW"), help="Compare two saved runs instead of searching")
    p.add_argument("--setup-only", action="store_true", help="Install the backend venv/browser and exit")
    p.add_argument("--extra", nargs=argparse.REMAINDER, default=[], help="Extra scraper flags after -- (e.g. -- --proxy ... --headful)")
    return p


def main() -> int:
    args = build_parser().parse_args()
    backend = pick_backend(args.backend)
    try:
        py = ensure_backend(backend)
    except RuntimeError as e:
        log(str(e))
        return 1

    if args.setup_only:
        print(f"Ready: {py} ({backend})")
        return 0

    if args.diff:
        return run([py, SCRAPER / "diff_runs.py", *args.diff], cwd=Path.cwd()).returncode

    cmd = [py, SCRAPER / SCRAPER_SCRIPTS[backend]]
    try:
        loc, note, is_israel_target = resolve_location(args.location)
    except UsageError as e:
        print(str(e), file=sys.stderr)
        print(f"EXIT: 2 — {EXIT_NOTES[2]}")
        return 2
    if args.query is not None:
        cmd += ["--query", args.query]
    if args.category is not None:
        cmd += ["--category", args.category]
    if loc is not None:
        cmd += ["--location", loc]
    if args.url is not None:
        cmd += ["--url", args.url]
    if args.urls_file is not None:
        cmd += ["--urls-file", args.urls_file]
    if args.max_results is not None:
        cmd += ["--max-results", str(args.max_results)]
    if args.details:
        cmd += ["--details"]
    if args.min_price is not None:
        cmd += ["--min-price", str(args.min_price)]
    if args.max_price is not None:
        cmd += ["--max-price", str(args.max_price)]
    if args.sort is not None:
        cmd += ["--sort", args.sort]
    if args.days_since_listed is not None:
        cmd += ["--days-since-listed", str(args.days_since_listed)]
    cmd += ["--format", args.format]

    out_path = Path(args.out) if args.out else Path(f"facebook_marketplace.{args.format}")
    if not out_path.is_absolute():
        out_path = Path.cwd() / out_path
    cmd += ["--out", out_path]

    extra = args.extra
    if extra and extra[0] == "--":
        extra = extra[1:]
    cmd += extra

    rc = run(cmd, cwd=Path.cwd()).returncode
    meta_path = out_path.with_name(out_path.name + ".meta.json")
    wrong_region = print_summary(out_path, meta_path, args.format, note, is_israel_target, args.max_results)
    if wrong_region and rc == 0:
        rc = EXIT_WRONG_REGION
    print(f"OUTPUT: {out_path} (+ {meta_path.name})")
    print(f"EXIT: {rc} — {EXIT_NOTES.get(rc, '')}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
