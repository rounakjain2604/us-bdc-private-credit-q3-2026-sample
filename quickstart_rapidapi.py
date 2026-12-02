#!/usr/bin/env python3
"""Stavice BDC Private Credit & SEC Covenants API: quickstart.

Standard library only (Python 3.8+).

  Offline (no key):  python3 quickstart_rapidapi.py
      Prints the top 10 rows of the bundled 25-row sample CSV.

  Live:              export RAPIDAPI_KEY="your-key"
                     python3 quickstart_rapidapi.py
      Queries /v1/bdc/dispersion, /v1/bdc/loans and /v1/sec/sox-weaknesses.

Optional environment variables:
  RAPIDAPI_HOST   override the RapidAPI host shown in your RapidAPI code snippet

API listing: https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api
Research hub: https://stavice.com/research/bdc-private-credit/

Code: MIT License. Data: internal analysis and attributed citation only;
no redistribution, resale, or AI/ML model training. Not investment advice.
"""

import csv
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_HOST = "stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com"
SAMPLE_CSV = Path(__file__).resolve().parent / "sample_25_disputed_bdc_loans.csv"
TIMEOUT_S = 20


def api_get(path, params=None):
    """GET a Stavice endpoint through RapidAPI and return the parsed JSON."""
    key = os.environ.get("RAPIDAPI_KEY", "").strip()
    host = os.environ.get("RAPIDAPI_HOST", DEFAULT_HOST).strip()
    query = "?" + urllib.parse.urlencode(params) if params else ""
    req = urllib.request.Request(
        f"https://{host}{path}{query}",
        headers={
            "X-RapidAPI-Key": key,
            "X-RapidAPI-Host": host,
            "Accept": "application/json",
            "User-Agent": "stavice-quickstart/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"HTTP {err.code} from {path}: {detail}") from None
    except urllib.error.URLError as err:
        raise SystemExit(f"Could not reach {host}: {err.reason}") from None


def show_dispersion():
    """Widest cross-BDC fair-value mark disagreements."""
    payload = api_get("/v1/bdc/dispersion", {"min_spread_bps": 2000, "limit": 10})
    print(f"\n== /v1/bdc/dispersion  (as of {payload.get('as_of')}, "
          f"{payload.get('total')} borrowers >= 2,000 bps) ==")
    for row in payload.get("data", []):
        print(f"{row['borrower'][:38]:<38} {row['tier'][:22]:<22} "
              f"${row['total_fv_m']:>7.1f}M {row['spread_bps']:>6,} bps  "
              f"{row['max_bdc']} {row['max_mark']:.1f} vs {row['min_bdc']} {row['min_mark']:.1f}")


def show_loans(borrower="pluralsight"):
    """Every BDC position in one borrower, with spread and mark."""
    payload = api_get("/v1/bdc/loans", {"borrower": borrower, "limit": 25})
    print(f"\n== /v1/bdc/loans?borrower={borrower}  ({payload.get('total')} positions) ==")
    for ln in payload.get("data", []):
        spread = f"S+{ln['sp']}" if ln.get("sp") is not None else "n/a"
        mark = f"{ln['mk']:.1f}%" if ln.get("mk") is not None else "n/a"
        fv = f"${ln['fv_m']:.1f}M" if ln.get("fv_m") is not None else "n/a"
        print(f"{ln['bdc']:<6} {ln['tier'][:24]:<24} {spread:>7} {fv:>9}  mark {mark:>7}  "
              f"PIK {'Y' if ln.get('pik') else 'N'}  mat {ln.get('mat') or 'n/a'}")


def show_sox_weaknesses(category="it general"):
    """Active SOX 404 material weaknesses, filtered by control category."""
    payload = api_get("/v1/sec/sox-weaknesses", {"category": category, "limit": 15})
    print(f"\n== /v1/sec/sox-weaknesses?category={category}  ({payload.get('total')} issuers) ==")
    for f in payload.get("data", []):
        mat = f.get("earliest_maturity_year") or "n/a"
        print(f"{f['ticker']:<6} {f['company'][:34]:<34} PCAOB {f.get('auditor_pcaob_id') or '?':>5}  "
              f"{(f.get('auditor_name') or '')[:24]:<24} maturity {mat}")


def show_offline_sample():
    if not SAMPLE_CSV.exists():
        raise SystemExit(f"Missing {SAMPLE_CSV.name}; run from the repository folder.")
    with SAMPLE_CSV.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    print(f"{SAMPLE_CSV.name}: {len(rows)} rows (as of {rows[0]['as_of_date']})\n")
    for r in rows[:10]:
        print(f"{r['rank']:>2}. {r['borrower'][:36]:<36} {r['seniority_tier'][:22]:<22} "
              f"${float(r['tracked_fv_usd_m']):>6.1f}M {int(r['mark_spread_bps']):>6,} bps  "
              f"{r['all_bdc_marks']}")
    print("\nSet RAPIDAPI_KEY to query the live API (18,804 loans, 985 SEC filers).")


def main():
    if not os.environ.get("RAPIDAPI_KEY", "").strip():
        show_offline_sample()
        return 0
    show_dispersion()
    show_loans()
    show_sox_weaknesses()
    return 0


if __name__ == "__main__":
    sys.exit(main())
