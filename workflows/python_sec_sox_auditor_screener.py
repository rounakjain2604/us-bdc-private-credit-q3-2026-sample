#!/usr/bin/env python3
"""Stavice Institutional Desk Workflow 2:
Paginated CPA Audit-Firm SOX 404 Material Weakness & Debt Refi-Wall Screener.

Zero external dependencies (Python 3.8+ standard library only).

Queries live Stavice endpoints on RapidAPI:
  - GET /v1/sec/sox-weaknesses  (39 active SOX 404 Material Weakness issuers)
  - GET /v1/sec/refi-wall       (476 SEC issuers maturing 2026–2028; 488 <= 2028 including 2024–2025)

Cross-references both feeds by issuer (ticker / CIK) to isolate "Dual-Trigger"
credits carrying BOTH an unremediated Item 9A SOX 404 Material Weakness AND an
upcoming debt refinancing maturity wall, tagged with CPA audit firm, PCAOB ID,
leverage/coverage covenants, 2027 DISE / IFRS 18 status, and SEC EDGAR accession.

Usage:
  # 1. Offline verification (0 API calls — validates against bundled fixture):
  python3 python_sec_sox_auditor_screener.py --offline-fixture

  # 2. Offline filter test + CSV export:
  python3 python_sec_sox_auditor_screener.py --offline-fixture --auditor "Pricewaterhouse" --out pwc_sox_sample.csv

  # 3. Live RapidAPI screen (3 API calls for full universe: 1 SOX + 2 Refi-Wall pages):
  export RAPIDAPI_KEY="your-rapidapi-key"
  python3 python_sec_sox_auditor_screener.py --auditor "Deloitte" --sector "Software" --out deloitte_sw.csv

RapidAPI Hub:
  https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api
Dataset Hub:
  https://stavice.com/data/debt-covenants/

Code: MIT License. Data: internal financial/commercial analysis and attributed
citation only; no redistribution, resale, or AI/ML model training. Not investment advice.
"""

import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_HOST = "stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com"
RAPIDAPI_URL = (
    "https://rapidapi.com/RounakJain--hBPXSL_f/api/"
    "stavice-private-credit-bdc-and-sec-covenants-api"
)
DEFAULT_FIXTURE = Path(__file__).resolve().parent / "fixtures" / "expected_totals_fixture.json"
TIMEOUT_S = 25
MAX_API_LIMIT = 250

CSV_COLUMNS = [
    "signal_tier",
    "ticker",
    "cik",
    "company",
    "sector",
    "regime",
    "auditor_name",
    "auditor_pcaob_id",
    "auditor_location",
    "sox_mw_active",
    "sox_icfr_effective",
    "sox_mw_categories",
    "earliest_maturity_year",
    "max_leverage_num",
    "min_coverage_num",
    "pricing_spread",
    "dise_ifrs18_status",
    "form",
    "filed_date",
    "q_filed_date",
    "accession",
    "filing_url",
    "sox_mw_summary",
    "diagnostic_hook",
]


class StaviceApiClient:
    """Thin standard-library RapidAPI client with automatic pagination and quota accounting."""

    def __init__(self, api_key: str, host: str = DEFAULT_HOST, timeout_s: int = TIMEOUT_S):
        self.api_key = api_key.strip()
        self.host = host.strip() or DEFAULT_HOST
        self.timeout_s = timeout_s
        self.requests_made = 0

    def get_json(self, path: str, params=None) -> dict:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None and str(v) != ""}
        query = ("?" + urllib.parse.urlencode(clean_params)) if clean_params else ""
        url = f"https://{self.host}{path}{query}"
        req = urllib.request.Request(
            url,
            headers={
                "X-RapidAPI-Key": self.api_key,
                "X-RapidAPI-Host": self.host,
                "Accept": "application/json",
                "User-Agent": "stavice-sox-screener/1.0",
            },
        )
        self.requests_made += 1
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", "replace")[:300]
            if err.code in (401, 403):
                raise SystemExit(
                    f"[HTTP {err.code}] Unauthorized for {path}.\n"
                    f"  Check RAPIDAPI_KEY and verify your active subscription at:\n"
                    f"  {RAPIDAPI_URL}\n"
                    f"  Expected X-RapidAPI-Host: {self.host}\n"
                    f"  Detail: {body}"
                ) from None
            if err.code == 429:
                retry_after = err.headers.get("Retry-After") if err.headers else None
                retry_msg = f" (Retry-After: {retry_after}s)" if retry_after else ""
                raise SystemExit(
                    f"[HTTP 429] Rate limit or monthly quota exceeded{retry_msg}.\n"
                    f"  RapidAPI plans: BASIC $0/mo (50 req/mo hard limit), PRO $29/mo (1,500 req/mo),\n"
                    f"  ULTRA $79/mo (Recommended), MEGA $199/mo (50,000 req/mo).\n"
                    f"  Manage plan: {RAPIDAPI_URL}\n"
                    f"  Detail: {body}"
                ) from None
            raise SystemExit(f"[HTTP {err.code}] Request failed for {path}: {body}") from None
        except urllib.error.URLError as err:
            raise SystemExit(
                f"[NETWORK ERROR] Could not reach {self.host}: {err.reason}\n"
                f"  Tip: run with --offline-fixture to test locally with zero network calls."
            ) from None

    def fetch_all_pages(self, path: str, params=None, page_size: int = MAX_API_LIMIT, max_pages: int = 10):
        page_size = max(1, min(MAX_API_LIMIT, int(page_size)))
        base_params = dict(params or {})
        rows = []
        offset = 0
        total = None
        pages = 0

        while pages < max_pages:
            page_params = dict(base_params)
            page_params["limit"] = page_size
            page_params["offset"] = offset
            payload = self.get_json(path, page_params)
            batch = payload.get("data", [])
            if total is None:
                total = int(payload.get("total", len(batch)))
            rows.extend(batch)
            pages += 1
            if not batch or len(rows) >= total:
                break
            offset += len(batch)

        return rows, (total if total is not None else len(rows))


def _extract_debt_m(record: dict):
    """Return numeric debt balance in USD millions if present on the record, else None."""
    for key in ("total_debt_m", "debt_m", "total_debt_usd_m", "fv_m"):
        val = record.get(key)
        if val is not None:
            try:
                return float(val)
            except (TypeError, ValueError):
                return None
    return None


def filter_records(
    records,
    auditor: str = "",
    sector: str = "",
    category: str = "",
    min_debt_m=None,
    strict_debt: bool = False,
    min_leverage=None,
    max_year=None,
    is_sox_feed: bool = False,
):
    """Apply consistent client-side filtering across both live and offline-fixture records."""
    aud_q = (auditor or "").strip().lower()
    sec_q = (sector or "").strip().lower()
    cat_q = (category or "").strip().lower()
    kept = []
    missing_debt_field_count = 0

    for row in records:
        if aud_q and aud_q not in (row.get("auditor_name") or "").lower():
            continue
        if sec_q and sec_q not in (row.get("sector") or "").lower():
            continue
        if is_sox_feed and cat_q and cat_q not in (row.get("sox_mw_categories") or "").lower():
            continue
        if max_year is not None and not is_sox_feed:
            yr = row.get("earliest_maturity_year")
            if yr is None or int(yr) > int(max_year):
                continue
        if min_leverage is not None:
            lev = row.get("max_leverage_num")
            if lev is None or float(lev) < float(min_leverage):
                continue
        if min_debt_m is not None:
            debt_val = _extract_debt_m(row)
            if debt_val is None:
                missing_debt_field_count += 1
                if strict_debt:
                    continue
            elif debt_val < float(min_debt_m):
                continue
        kept.append(row)

    return kept, missing_debt_field_count


def merge_sox_and_refi(sox_rows, refi_rows):
    """Cross-reference SOX 404 Material Weakness issuers with Refi-Wall issuers."""
    merged = {}

    def issuer_key(row):
        return (row.get("ticker") or "", row.get("cik") or "")

    for row in sox_rows:
        key = issuer_key(row)
        rec = dict(row)
        rec["_in_sox"] = True
        rec["_in_refi"] = False
        merged[key] = rec

    for row in refi_rows:
        key = issuer_key(row)
        if key in merged:
            merged[key]["_in_refi"] = True
            for k, v in row.items():
                if merged[key].get(k) in (None, "") and v not in (None, ""):
                    merged[key][k] = v
        else:
            rec = dict(row)
            rec["_in_sox"] = False
            rec["_in_refi"] = True
            merged[key] = rec

    tier_rank = {
        "DUAL_TRIGGER (SOX_MW + REFI_WALL)": 0,
        "SOX_MW_ONLY": 1,
        "REFI_WALL_ONLY": 2,
    }

    results = []
    for rec in merged.values():
        in_sox = rec.pop("_in_sox")
        in_refi = rec.pop("_in_refi")
        if in_sox and in_refi:
            rec["signal_tier"] = "DUAL_TRIGGER (SOX_MW + REFI_WALL)"
        elif in_sox:
            rec["signal_tier"] = "SOX_MW_ONLY"
        else:
            rec["signal_tier"] = "REFI_WALL_ONLY"
        results.append(rec)

    results.sort(
        key=lambda r: (
            tier_rank[r["signal_tier"]],
            r.get("earliest_maturity_year") if r.get("earliest_maturity_year") is not None else 9999,
            r.get("ticker") or "",
        )
    )
    return results


def verify_fixture(fixture: dict) -> list:
    """Validate bundled fixture invariants and return a list of verification checks."""
    checks = []
    exp_bdc = fixture["expected_totals"]["bdc"]
    exp_sec = fixture["expected_totals"]["sec"]
    samples = fixture["sample_endpoints"]
    sox_ep = samples["/v1/sec/sox-weaknesses"]
    refi_ep = samples["/v1/sec/refi-wall"]
    disp_ep = samples["/v1/bdc/dispersion"]

    assert exp_bdc["total_debt_loans"] == 18804, f"Unexpected BDC loans total: {exp_bdc['total_debt_loans']}"
    assert exp_bdc["cross_bdc_disputed_count"] == 560, "Unexpected BDC dispersion count"
    assert exp_bdc["cross_bdc_gt500bps"] == 172, "Unexpected BDC >=500 bps dispersion count"
    assert exp_bdc["distressed_lt85_fv_usd_b"] == 15.62, "Unexpected BDC distressed <85c FV"
    assert exp_sec["total_issuers"] == 985, "Unexpected SEC total_issuers"
    assert exp_sec["sox_active_mw_count"] == 39, "Unexpected SOX MW total"
    assert exp_sec["maturing_2026_2028"] == 476, "Unexpected 2026-2028 refi-wall count"
    assert exp_sec["refi_wall_le_2028_count"] == 488, "Unexpected Refi-Wall <=2028 total"
    assert exp_sec["dual_trigger_sox_and_refi_le_2028_count"] == 16, "Unexpected dual-trigger total"

    assert sox_ep["total"] == exp_sec["sox_active_mw_count"]
    assert sox_ep["count"] == len(sox_ep["data"])
    assert all(r.get("sox_mw_active") is True for r in sox_ep["data"]), "Non-MW row in SOX fixture"
    assert all(r.get("ticker") and r.get("accession") for r in sox_ep["data"]), "Missing ticker/accession in SOX"

    assert refi_ep["total"] == exp_sec["refi_wall_le_2028_count"]
    assert refi_ep["count"] == len(refi_ep["data"])
    assert all(
        r.get("earliest_maturity_year") is not None and r["earliest_maturity_year"] <= 2028
        for r in refi_ep["data"]
    ), "Out-of-range maturity in Refi-Wall fixture"

    assert disp_ep["total"] == exp_bdc["cross_bdc_disputed_count"]
    assert len(disp_ep["data"]) == 5

    sample_counts = fixture["fixture_sample_counts"]
    overlap_tickers = {r["ticker"] for r in sox_ep["data"]} & {r["ticker"] for r in refi_ep["data"]}
    assert len(sox_ep["data"]) == sample_counts["sox_weaknesses_sample_rows"]
    assert len(refi_ep["data"]) == sample_counts["refi_wall_sample_rows"]
    assert len(overlap_tickers) == sample_counts["dual_trigger_sample_rows"]

    checks.append(
        f"BDC Universe totals verified: {exp_bdc['total_debt_loans']:,} loans | "
        f"${exp_bdc['total_debt_fv_usd_b']}B FV | {exp_bdc['bdc_count']} BDCs | "
        f"{exp_bdc['cross_bdc_disputed_count']} disputed (>=100 bps)"
    )
    checks.append(
        f"SEC Universe totals verified: {exp_sec['total_issuers']:,} filers | "
        f"{exp_sec['sox_active_mw_count']} active SOX 404 MWs ({exp_sec['sox_mw_pct']}%) | "
        f"{exp_sec['refi_wall_le_2028_count']} Refi-Wall <=2028 | "
        f"{exp_sec['dual_trigger_sox_and_refi_le_2028_count']} Dual-Trigger overlap"
    )
    checks.append(
        f"Sample fixture schema verified: {len(sox_ep['data'])} SOX rows, "
        f"{len(refi_ep['data'])} Refi-Wall rows, {len(overlap_tickers)} Dual-Trigger sample matches"
    )
    return checks


def write_csv(out_path: Path, rows: list):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def print_report(
    merged_rows: list,
    sox_total_api: int,
    refi_total_api: int,
    sox_matched: int,
    refi_matched: int,
    mode_label: str,
    requests_made: int,
    missing_debt_notice: bool,
    dual_only: bool,
):
    dual = [r for r in merged_rows if r["signal_tier"].startswith("DUAL_TRIGGER")]
    sox_only = [r for r in merged_rows if r["signal_tier"] == "SOX_MW_ONLY"]
    refi_only = [r for r in merged_rows if r["signal_tier"] == "REFI_WALL_ONLY"]

    print(f"\n=== Stavice SEC SOX 404 & Refi-Wall Screener ({mode_label}) ===")
    print(f"API / Fixture Totals : /v1/sec/sox-weaknesses={sox_total_api} | /v1/sec/refi-wall={refi_total_api}")
    print(f"Filtered Records     : SOX={sox_matched} | Refi-Wall={refi_matched} | Merged Unique={len(merged_rows)}")
    print(
        f"Signal Breakdown     : DUAL_TRIGGER={len(dual)} | "
        f"SOX_MW_ONLY={len(sox_only)} | REFI_WALL_ONLY={len(refi_only)}"
    )
    print(f"RapidAPI Calls Used  : {requests_made}")

    if missing_debt_notice:
        print(
            "\n[Note on --min-debt-m] Current v1.0 /v1/sec/* compact records track covenant leverage\n"
            "  (max_leverage_num), coverage (min_coverage_num), pricing_spread, and earliest_maturity_year\n"
            "  rather than a total_debt_m balance column. Rows without total_debt_m were preserved\n"
            "  (pass --strict-debt to drop rows lacking total_debt_m, or use --min-leverage)."
        )

    sox_combined = dual + sox_only
    if sox_combined:
        auditor_counts = Counter((r.get("auditor_name") or "(Unspecified)") for r in sox_combined)
        print("\nTop CPA Audit Firms in Matched SOX 404 Material Weakness Cohort:")
        for aud_name, cnt in auditor_counts.most_common(8):
            print(f"  {cnt:>3}  {aud_name}")

    display_rows = dual if dual_only else merged_rows
    heading = "Dual-Trigger Watchlist (SOX 404 MW + Refi-Wall)" if dual_only else "Top Screened Issuers (Dual-Trigger First)"
    print(f"\n{heading} (showing up to 20 of {len(display_rows)}):")
    print(
        f"{'TIER':<13} {'TICKER':<7} {'COMPANY':<28} {'MAT':>4} {'LEV':>5} "
        f"{'PCAOB':>5} {'AUDITOR':<26} {'ACCESSION'}"
    )
    print("-" * 116)
    for row in display_rows[:20]:
        tier_short = (
            "DUAL_TRIGGER"
            if row["signal_tier"].startswith("DUAL")
            else ("SOX_ONLY" if row["signal_tier"] == "SOX_MW_ONLY" else "REFI_ONLY")
        )
        mat = str(row.get("earliest_maturity_year") or "n/a")
        lev = f"{row['max_leverage_num']:.1f}x" if row.get("max_leverage_num") is not None else "n/a"
        pcaob = str(row.get("auditor_pcaob_id") or "?")
        aud = (row.get("auditor_name") or "")[:26]
        comp = (row.get("company") or "")[:28]
        acc = row.get("accession") or ""
        print(f"{tier_short:<13} {row.get('ticker', ''):<7} {comp:<28} {mat:>4} {lev:>5} {pcaob:>5} {aud:<26} {acc}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Screen SEC mid-cap & IFRS 20-F issuers across Stavice /v1/sec/sox-weaknesses "
            "and /v1/sec/refi-wall by CPA audit firm, SIC sector, maturity wall, and leverage."
        )
    )
    parser.add_argument("--auditor", default="", help="CPA audit firm substring filter (e.g. 'Pricewaterhouse', 'Deloitte', 'Baker Tilly')")
    parser.add_argument("--sector", default="", help="SEC SIC sector substring filter (e.g. 'Software', 'Pharmaceutical', 'Health')")
    parser.add_argument("--category", default="", help="SOX 404 MW control category filter (e.g. 'IT General', 'Revenue')")
    parser.add_argument("--min-debt-m", type=float, default=None, help="Minimum total debt ($M) when total_debt_m is present in payload")
    parser.add_argument("--strict-debt", action="store_true", help="With --min-debt-m, drop rows that do not include a total_debt_m field")
    parser.add_argument("--min-leverage", type=float, default=None, help="Minimum max_leverage_num covenant threshold (e.g. 3.5)")
    parser.add_argument("--max-year", type=int, default=2028, help="Refi-wall upper maturity year (2026-2035, default: 2028)")
    parser.add_argument("--dual-only", action="store_true", help="Output only Dual-Trigger issuers (active SOX 404 MW + Refi-Wall)")
    parser.add_argument("--max-pages", type=int, default=10, help="Pagination safety cap per endpoint (250 rows/page, default: 10)")
    parser.add_argument("--out", default="", help="Optional output CSV path (UTF-8)")
    parser.add_argument("--offline-fixture", action="store_true", help="Run offline against bundled expected_totals_fixture.json (0 API calls)")
    parser.add_argument("--fixture-path", default=str(DEFAULT_FIXTURE), help="Path to offline verification fixture JSON")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    max_year = max(2026, min(2035, int(args.max_year)))

    if args.offline_fixture:
        fixture_path = Path(args.fixture_path)
        if not fixture_path.exists():
            raise SystemExit(f"Offline fixture not found: {fixture_path}")
        fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
        checks = verify_fixture(fixture)
        print("=== Offline Fixture Verification: PASS ===")
        for line in checks:
            print(f"  [OK] {line}")

        sox_ep = fixture["sample_endpoints"]["/v1/sec/sox-weaknesses"]
        refi_ep = fixture["sample_endpoints"]["/v1/sec/refi-wall"]
        sox_raw, sox_total_api = sox_ep["data"], int(sox_ep["total"])
        refi_raw, refi_total_api = refi_ep["data"], int(refi_ep["total"])
        requests_made = 0
        mode_label = f"OFFLINE FIXTURE · {fixture_path.name}"
    else:
        api_key = os.environ.get("RAPIDAPI_KEY", "").strip()
        if not api_key:
            raise SystemExit(
                "RAPIDAPI_KEY environment variable is not set.\n"
                "  Live usage:    export RAPIDAPI_KEY='your-key' && python3 python_sec_sox_auditor_screener.py\n"
                "  Offline check: python3 python_sec_sox_auditor_screener.py --offline-fixture\n"
                f"  Subscribe:     {RAPIDAPI_URL}"
            )
        host = os.environ.get("RAPIDAPI_HOST", DEFAULT_HOST).strip()
        client = StaviceApiClient(api_key=api_key, host=host)

        sox_params = {}
        if args.auditor:
            sox_params["auditor"] = args.auditor
        if args.category:
            sox_params["category"] = args.category

        sox_raw, sox_total_api = client.fetch_all_pages(
            "/v1/sec/sox-weaknesses", params=sox_params, max_pages=args.max_pages
        )
        refi_raw, refi_total_api = client.fetch_all_pages(
            "/v1/sec/refi-wall", params={"max_year": max_year}, max_pages=args.max_pages
        )
        requests_made = client.requests_made
        mode_label = f"LIVE RapidAPI · max_year<={max_year}"

    sox_filtered, miss_debt_sox = filter_records(
        sox_raw,
        auditor=args.auditor,
        sector=args.sector,
        category=args.category,
        min_debt_m=args.min_debt_m,
        strict_debt=args.strict_debt,
        min_leverage=args.min_leverage,
        is_sox_feed=True,
    )
    refi_filtered, miss_debt_refi = filter_records(
        refi_raw,
        auditor=args.auditor,
        sector=args.sector,
        min_debt_m=args.min_debt_m,
        strict_debt=args.strict_debt,
        min_leverage=args.min_leverage,
        max_year=max_year,
        is_sox_feed=False,
    )

    merged = merge_sox_and_refi(sox_filtered, refi_filtered)
    output_rows = (
        [r for r in merged if r["signal_tier"].startswith("DUAL_TRIGGER")]
        if args.dual_only
        else merged
    )

    print_report(
        merged_rows=merged,
        sox_total_api=sox_total_api,
        refi_total_api=refi_total_api,
        sox_matched=len(sox_filtered),
        refi_matched=len(refi_filtered),
        mode_label=mode_label,
        requests_made=requests_made,
        missing_debt_notice=(args.min_debt_m is not None and (miss_debt_sox + miss_debt_refi) > 0),
        dual_only=args.dual_only,
    )

    if args.out:
        out_path = Path(args.out)
        write_csv(out_path, output_rows)
        print(f"\nWrote {len(output_rows)} rows to {out_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
