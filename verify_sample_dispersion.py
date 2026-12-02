#!/usr/bin/env python3
"""
Zero-dependency verifier for sample_25_disputed_bdc_loans.csv.
Recomputes every cross-BDC mark spread from high_mark_pct and low_mark_pct,
validates all 25 rows have 2026-09-30 common-date SEC EDGAR URLs, and prints
a concise sector summary plus the top 5 spot-checkable filing pairs.
"""

from collections import Counter
import csv
from pathlib import Path
import sys


def main() -> int:
    csv_path = Path(__file__).resolve().parent / "sample_25_disputed_bdc_loans.csv"
    with csv_path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert len(rows) == 25, f"Expected 25 rows, got {len(rows)}"

    mismatches = 0
    sector_counts: Counter[str] = Counter()
    for r in rows:
        hi = float(r["high_mark_pct"])
        lo = float(r["low_mark_pct"])
        expected_bps = round((hi - lo) * 100)
        actual_bps = int(r["mark_spread_bps"])
        if expected_bps != actual_bps:
            mismatches += 1
            print(f"MISMATCH rank={r['rank']} {r['borrower']}: expected {expected_bps}, got {actual_bps}")
        assert r["as_of_date"] == "2026-09-30", f"Non-canonical date on {r['borrower']}: {r['as_of_date']}"
        assert r["high_mark_edgar_url"].startswith("https://www.sec.gov/Archives/edgar/"), "Bad high URL"
        assert r["low_mark_edgar_url"].startswith("https://www.sec.gov/Archives/edgar/"), "Bad low URL"
        sector_counts[r["sector"]] += 1

    print(f"Verified {len(rows)}/25 same-date (2026-09-30) rows | spread mismatches: {mismatches}")
    print("\nTop 5 spot-checkable pairs (click both SEC EDGAR filings to verify):")
    for r in rows[:5]:
        print(
            f"  #{r['rank']} {r['borrower']} ({r['seniority_tier']}, ${float(r['tracked_fv_usd_m']):.1f}M, "
            f"{int(r['mark_spread_bps']):,} bps)"
        )
        print(f"     High: {r['high_mark_bdc']} {r['high_mark_pct']}% -> {r['high_mark_accession']} ({r['high_mark_edgar_url']})")
        print(f"     Low : {r['low_mark_bdc']} {r['low_mark_pct']}% -> {r['low_mark_accession']} ({r['low_mark_edgar_url']})")

    print("\nSector mix in 25-row sample:")
    for sec, cnt in sector_counts.most_common():
        print(f"  {sec}: {cnt}")

    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
