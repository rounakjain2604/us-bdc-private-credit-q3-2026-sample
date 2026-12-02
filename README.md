# Stavice Private Credit (BDC) & SEC Covenants Starter Kit (Q3 2026)

The same borrower/seniority grouping, on the same **30 September 2026** reporting date — and US Business Development Companies (BDCs) still carry it at very different fair values.

## Why Not Just Download Free SEC DERA `soi.tsv` or Run `edgartools`?

The SEC's DERA already publishes raw monthly BDC Schedules of Investments (`soi.tsv`), and open-source parsers like `edgartools` fetch individual filings cleanly. That raw layer is free — and **it does not give you cross-BDC mark dispersion**:

| Problem in Raw `soi.tsv` / Per-Filing Parsers | What This Dataset & API Solves |
|---|---|
| Same borrower spelled 3–5 ways across BDCs (`"Plasma Buyer, LLC"` vs `"PathGroup"`) | Canonicalized `(borrower, seniority_tier)` matching across all 40 US BDCs |
| Mixed reporting dates (`MRCC` `2025-12-31`, `SAR` `2026-08-31`) create fake spreads | **Strictly same-date `2026-09-30`** (`38` aligned BDCs; `MRCC`/`SAR` excluded from pairs) |
| Warrants, common equity, subtotals & tiny-cost revolvers pollute FV/Cost ratios | Filtered debt-only positions with `sum(FV) / sum(Cost)` aggregated per BDC & `<= 130%` guard |
| Manual cross-checking requires opening 2–8 separate 10-Q/10-K filings | **Exact SEC EDGAR accession numbers & clickable `sec.gov` URLs** on both high-mark & low-mark legs |

**Headline Q3 2026 Same-Date (`2026-09-30`) Dispersion Distribution (`560` pairs `>= 100 bps` · `172` pairs `>= 500 bps`):**
- `100–249 bps`: **255** pairs (`45.5%`)
- `250–499 bps`: **133** pairs (`23.8%`)
- `500–999 bps`: **83** pairs (`14.8%`)
- `1,000–2,499 bps`: **60** pairs (`10.7%`)
- `2,500+ bps`: **29** pairs (`5.2%`)

This starter kit bundles the **free 25-row sample CSV** (now with direct `high_mark_accession` / `low_mark_accession` & `sec.gov` URLs on every row), a zero-dependency verification script (`verify_sample_dispersion.py`), a reproducible Jupyter notebook (`bdc_dispersion_repro.ipynb`), and **two plug-and-play institutional desk workflows** for the live Stavice API on RapidAPI.

- **BDC Private Credit Universe:** `560` strictly same-date (`2026-09-30`) cross-BDC disputed pairs (`>= 100 bps`; `172 >= 500 bps`), spanning `18,804` debt positions (`$285.3B` fair value; `$15.62B` marked `<85¢`; `8,266` canonical borrowers across `40` US BDCs)
- **SEC Covenants, 2027 DISE / IFRS 18 & SOX 404 Universe:** `985` public filers (`900` US mid-caps + `85` IFRS `20-F` filers — `73.4%` still disclosing they are evaluating ahead of the first in-scope fiscal year starting `1 Jan 2027`), `981` CPA audit-firm & PCAOB ID tags, `39` active Item 9A SOX 404 Material Weaknesses, `476` issuers maturing `2026–2028` (`351` still evaluating DISE/IFRS 18; `15` Dual-Trigger MW + `2026–2028` maturity)
- **Source:** Public SEC EDGAR Q3 2026 `10-Q`/`10-K` XBRL Schedules of Investments & FY2025/2026 `10-K`/`20-F`/`10-Q` filings. Every figure traces back to a public SEC filing.

**Live RapidAPI Hub:** https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api  
**RapidAPI Host Header:** `stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com`  
**BDC Research Hub:** https://stavice.com/research/bdc-private-credit/ (`$249` Software Slice / `$699` Analyst / `$1,999` Fund)  
**SEC Covenants & SOX Hub:** https://stavice.com/data/debt-covenants/

---

## RapidAPI Plans & Live Endpoints

| Plan | Monthly Price | Quota | Best For |
|---|---:|---:|---|
| **BASIC** | `$0/mo` | `50 req/mo` (hard limit) | Testing Excel Power Query slices (`2–4` calls/refresh) & SOX screeners (`3` calls/run) |
| **PRO** | `$29/mo` | `1,500 req/mo` | Weekly desk refreshes across multiple BDCs, sectors, and SEC audit monitors |
| **ULTRA** *(Recommended)* | `$79/mo` | High-volume desk tier | Full-universe BDC pagination + automated quarterly SEC covenant & SOX feeds |
| **MEGA** | `$199/mo` | `50,000 req/mo` | Quant screens, multi-analyst internal apps, and institutional valuation workflows |

### All 7 Live Endpoints (`limit` default `50`, max `250`; pagination via `offset`)

| Endpoint | Query Parameters | Purpose |
|---|---|---|
| `GET /v1/health` | *(none)* | Service status, dataset version (`2026-Q3-v1.0`), and full universe coverage counts |
| `GET /v1/bdc/benchmarks` | *(none)* | Aggregate Q3 2026 spreads, yields, PIK counts, and distressed (`<85%`) marks by sector, seniority tier, and BDC |
| `GET /v1/bdc/dispersion` | `min_spread_bps` (default `100`), `sector`, `q`, `limit`, `offset` | Cross-BDC fair-value mark disagreements sorted by `spread_bps` descending |
| `GET /v1/bdc/loans` | `bdc`, `borrower`, `sector`, `tier`, `maturity_year`, `min_spread_bps`, `max_fv_cost_pct`, `pik_only`, `limit`, `offset` | Search all `18,804` Q3 2026 BDC private credit debt positions |
| `GET /v1/sec/filers` | `ticker`, `regime` (`US_GAAP`/`IFRS`), `dise_status`, `auditor`, `sox_mw_only`, `min_leverage`, `maturity_year`, `limit`, `offset` | Full `985`-issuer SEC debt covenant, 2027 DISE / IFRS 18 readiness, and SOX 404 ICFR records |
| `GET /v1/sec/sox-weaknesses` | `auditor`, `category`, `limit`, `offset` | Active Item 9A SOX 404 Material Weakness feed (`39` issuers) with CPA audit firm & PCAOB ID |
| `GET /v1/sec/refi-wall` | `max_year` (default `2028`, range `2026–2035`), `limit`, `offset` | Corporate debt refinancing maturity wall (`476` issuers maturing `2026–2028`; `488` `<= 2028`) sorted by earliest maturity year |

All paginated list endpoints return `{ total, limit, offset, count, data: [...] }`.

---

## Plug-and-Play Institutional Desk Workflows

### Workflow 1: Excel Power Query — BDC Lender Exposure & Mark Dispersion Refresh
- **Script:** [`workflows/excel_power_query_bdc_lender_exposure.m`](./workflows/excel_power_query_bdc_lender_exposure.m)
- **5-Minute Setup Guide:** [`workflows/EXCEL_POWER_QUERY_GUIDE.md`](./workflows/EXCEL_POWER_QUERY_GUIDE.md)

Paste the M script into **Excel → Data → Get Data → From Other Sources → Blank Query → Advanced Editor**, set `RapidApiKey`, `BdcTicker` (e.g. `OBDC` or `ARCC`), and `Sector` (e.g. `Software`), and click **Close & Load**. The query fetches `/v1/bdc/loans` and `/v1/bdc/dispersion`, left-joins them on `(Canonical_Borrower, Seniority_Tier)`, types every column (`FV_to_Cost_Pct`, `Spread_bps`, `Reporting_Date`, `SEC_Accession`, `Mark_Dispersion_bps`, `Mark_vs_Peer_High_bps`), and surfaces clear HTTP `401`/`429` messages. Default `OBDC` + `Software` uses just **2 RapidAPI requests** (`101` loans, `35` matched cross-BDC disputed credits).

### Workflow 2: Python Paginated CPA Audit-Firm SOX 404 Material Weakness & Refi-Wall Screener
- **Script:** [`workflows/python_sec_sox_auditor_screener.py`](./workflows/python_sec_sox_auditor_screener.py)
- **Verification Fixture:** [`workflows/fixtures/expected_totals_fixture.json`](./workflows/fixtures/expected_totals_fixture.json)

Zero-external-dependency Python 3.8+ CLI (`urllib.request`, `csv`, `json`, `argparse`) that paginates `/v1/sec/sox-weaknesses` and `/v1/sec/refi-wall`, cross-references both feeds to isolate **Dual-Trigger** credits (active SOX 404 Material Weakness + upcoming maturity wall), handles HTTP `401`/`429` cleanly, and exports UTF-8 CSVs.

```bash
# 1. Verify offline in 2 seconds (0 API calls, checks bundled fixture totals & schema):
python3 workflows/python_sec_sox_auditor_screener.py --offline-fixture

# 2. Filter offline fixture by CPA audit firm and export CSV:
python3 workflows/python_sec_sox_auditor_screener.py --offline-fixture --auditor "Pricewaterhouse" --out pwc_sample.csv

# 3. Live RapidAPI screen (full universe = 3 requests: 1 SOX page + 2 Refi-Wall pages):
export RAPIDAPI_KEY="your-rapidapi-key"
python3 workflows/python_sec_sox_auditor_screener.py --auditor "Deloitte" --sector "Software" --max-year 2028 --out deloitte_sw.csv
```

Supported flags: `--auditor`, `--sector`, `--category`, `--min-debt-m`, `--min-leverage`, `--max-year`, `--dual-only`, `--out`, `--max-pages`, `--offline-fixture`.

---

## Top 10 Cross-BDC Mark Disagreements (30 Sep 2026)

A "mark" is reported fair value as a percentage of amortized cost (par where cost is not disclosed). `Spread (bps)` is the highest BDC mark minus the lowest across lenders holding the same borrower and seniority tier on **30 September 2026**.

| # | Borrower | Seniority | BDCs | Tracked FV | High Mark | Low Mark | Spread (bps) |
|---|---|---|---:|---:|---|---|---:|
| 1 | ATX Networks Corp. | 1L Senior Secured | 2 | $38.8M | 100.00 (FSK) | 33.02 (GSBD) | 6,698 |
| 2 | Teasdale Foods, Inc. | 1L Senior Secured | 2 | $67.6M | 84.10 (ARCC) | 33.43 (MSDL) | 5,067 |
| 3 | PathGroup (Plasma Buyer, LLC) | 1L Senior Secured | 5 | $125.6M | 100.00 (CCAP) | 49.65 (OCIC) | 5,035 |
| 4 | Redstone Holdco 2 LP | 1L Senior Secured | 2 | $17.5M | 89.04 (PSEC) | 41.71 (PSBD) | 4,733 |
| 5 | Pluralsight, LLC | 1L Senior Secured | 8 | $96.8M | 43.35 (GSBD) | 5.65 (GBDC) | 3,770 |
| 6 | Lido Advisors | Preferred / Hybrid Debt | 2 | $16.0M | 124.00 (FSK) | 90.74 (ARCC) | 3,326 |
| 7 | Help/Systems Holdings, Inc. | 2L Senior Secured | 3 | $19.8M | 78.50 (MSDL) | 47.50 (PSBD) | 3,100 |
| 8 | SEKO Global Logistics Network, LLC | 1L Senior Secured | 4 | $65.1M | 94.04 (BCRED) | 63.60 (NCDL) | 3,044 |
| 9 | Efficient Collaborative Retail Marketing Company, LLC | 1L Senior Secured | 2 | $28.3M | 88.75 (BCSF) | 59.20 (PFLT) | 2,955 |
| 10 | Securonix, Inc. | 1L Senior Secured | 4 | $70.2M | 76.92 (OBDC) | 48.07 (MSDL) | 2,885 |

Rows 11–25 in `sample_25_disputed_bdc_loans.csv` include LogRhythm ($42.9M, 6 BDCs, 2,864 bps), Inovalon Holdings ($241.5M, 2,748 bps), Datavant ($42.8M, 2,562 bps), Kaseya ($97.8M, 2,364 bps), PetVet Care Centers ($28.5M, 2,117 bps), and Recovery Solutions Parent ($45.5M, 2,801 bps).

---

## Common-Date Methodology Note (`30 Sep 2026`)

All cross-BDC mark dispersion comparisons are anchored strictly to the **38 calendar-quarter BDCs** reporting as of **30 September 2026** (`as_of: "2026-09-30"`; `MRCC` 2025-12-31 and `SAR` 2026-08-31 are excluded from dispersion so every spread is same-date). Anchoring cross-lender comparisons to a single common valuation date eliminates calendar-timing noise: when two BDCs carry the same `1L Senior Secured` borrower `2,000+ bps` apart on `2026-09-30`, the gap reflects genuine valuation-committee dispersion (ASC 820 Level 3 inputs, PIK capitalization assumptions, or restructuring recovery scenarios) rather than stale reporting periods. Each BDC's mark is computed as `sum(Fair Value) / sum(Amortized Cost) × 100` across its tranches in that seniority tier (with marks > 130% of cost left out as cost-basis/equity-like artifacts).

---

## Files Included

| File | Description |
|---|---|
| `sample_25_disputed_bdc_loans.csv` | Free 25-row sample (`>= $10M` tracked FV), 19 columns including direct `high_mark_accession` / `low_mark_accession` & `sec.gov` URLs, UTF-8 CSV |
| `verify_sample_dispersion.py` | Zero-dependency Python verifier: recomputes all 25 spreads (`round((high - low) * 100)`), checks `0` mismatches, and prints clickable SEC EDGAR URLs |
| `bdc_dispersion_repro.ipynb` | Reproducible Jupyter / Kaggle notebook recomputing the 25-row dispersion table, sector summary, and EDGAR verification links |
| `quickstart_rapidapi.py` | Python 3.8+ stdlib quickstart (prints sample offline, or queries `/v1/bdc/dispersion`, `/v1/bdc/loans`, `/v1/sec/sox-weaknesses` when `RAPIDAPI_KEY` is set) |
| `workflows/excel_power_query_bdc_lender_exposure.m` | Copy-paste Power Query M script joining `/v1/bdc/loans` + `/v1/bdc/dispersion` into typed Excel columns |
| `workflows/EXCEL_POWER_QUERY_GUIDE.md` | 5-minute Excel analyst setup guide, field dictionary, and 50 req/mo free-tier request budget |
| `workflows/python_sec_sox_auditor_screener.py` | Paginated stdlib Python CLI cross-referencing `/v1/sec/sox-weaknesses` + `/v1/sec/refi-wall` with `--offline-fixture` verification |
| `workflows/fixtures/expected_totals_fixture.json` | Machine-verified universe totals and public-sample API envelopes for zero-API-call script validation |
| `kaggle-dataset-metadata.json` | Live Kaggle dataset metadata ([Kaggle mirror](https://www.kaggle.com/datasets/rounak2604/us-bdc-private-credit-mark-dispersion-q3-2026)) |

---

## Exact Field Dictionary

### 1. Sample CSV (`sample_25_disputed_bdc_loans.csv`)

| Column | Description |
|---|---|
| `rank` | `1` = widest cross-BDC mark disagreement in the sample |
| `borrower` | Canonical borrower name normalized across BDC filings |
| `sector` | Stavice 12-sector classification |
| `seniority_tier` | `1L Senior Secured`, `1L Revolver / DDTL`, `2L Senior Secured`, `Preferred / Hybrid Debt`, etc. |
| `bdc_count` | Number of BDCs holding this borrower in this seniority tier |
| `tracked_fv_usd_m` | Combined fair value across holding BDCs (USD millions) |
| `high_mark_pct`, `high_mark_bdc` | Highest reported mark (%) and reporting BDC ticker |
| `low_mark_pct`, `low_mark_bdc` | Lowest reported mark (%) and reporting BDC ticker |
| `mark_spread_bps` | High minus low mark in basis points |
| `all_bdc_marks` | Every holder's mark, e.g. `OBDC: 84.1%, ARCC: 42.0%, GBDC: 5.7%` |
| `as_of_date` | Common SEC 10-Q reporting date (`2026-09-30`) |
| `source`, `license` | Filing source and embedded license notice |

### 2. Live API — `/v1/bdc/loans` & `/v1/bdc/dispersion`

| Endpoint | Key | Type | Meaning |
|---|---|---|---|
| `/v1/bdc/loans` | `bdc` | string | BDC ticker (`OBDC`, `ARCC`, `BCRED`, etc.) |
| `/v1/bdc/loans` | `cb` | string | Canonical borrower name |
| `/v1/bdc/loans` | `sec` | string | Stavice 12-sector classification |
| `/v1/bdc/loans` | `tier` | string | Facility seniority tier |
| `/v1/bdc/loans` | `ref` | string | Reference rate (`SOFR`, `EURIBOR`, `Fixed`, `Other`) |
| `/v1/bdc/loans` | `mat` | int / null | Contractual maturity year |
| `/v1/bdc/loans` | `sp` | int / null | Contractual credit spread over reference rate (bps) |
| `/v1/bdc/loans` | `ai` | float / null | All-in coupon (%) |
| `/v1/bdc/loans` | `pik` | int (`0`/`1`) | Active Payment-in-Kind flag |
| `/v1/bdc/loans` | `fv_m` | float / null | Reported fair value (USD millions) |
| `/v1/bdc/loans` | `mk` | float / null | Fair value / amortized cost mark (%) |
| `/v1/bdc/dispersion` | `borrower`, `sector`, `tier` | string | Canonical borrower, sector, and seniority tier |
| `/v1/bdc/dispersion` | `bdc_count`, `total_fv_m` | int, float | Number of holding BDCs and combined fair value ($M) |
| `/v1/bdc/dispersion` | `max_mark`, `max_bdc`, `min_mark`, `min_bdc` | float, string | Highest/lowest marks (%) and reporting BDC tickers |
| `/v1/bdc/dispersion` | `spread_bps`, `breakdown` | int, string | Cross-BDC mark spread (bps) and full holder breakdown string |

### 3. Live API — `/v1/sec/filers`, `/v1/sec/sox-weaknesses`, `/v1/sec/refi-wall`

| Key | Type | Meaning |
|---|---|---|
| `ticker`, `cik`, `company`, `sector`, `regime` | string | Issuer ticker, 10-digit SEC CIK, company name, SIC sector, `US_GAAP` or `IFRS` |
| `auditor_name`, `auditor_pcaob_id`, `auditor_location` | string | PCAOB-registered CPA audit firm, PCAOB ID, and engagement city |
| `sox_icfr_effective`, `sox_mw_active`, `sox_mw_categories`, `sox_mw_summary` | string / bool | Item 9A ICFR conclusion, active Material Weakness flag, control categories, and summary |
| `earliest_maturity_year`, `max_leverage_num`, `min_coverage_num`, `pricing_spread` | int / float / string | Debt refinancing maturity wall year, numeric financial covenants, and stated pricing grid |
| `dise_ifrs18_status`, `dise_ifrs18_note` | string | 2027 FASB ASU 2024-03 (DISE) / IFRS 18 adoption readiness (`Evaluating`, `Quantified`, `Not Disclosed`) |
| `form`, `filed_date`, `q_filed_date`, `accession`, `filing_url` | string | Exact SEC EDGAR filing type (`10-K`/`20-F`), filing dates, accession number, and direct EDGAR URL |

---

## Quickstart (CLI)

```bash
# Offline (prints top 10 rows of the bundled 25-row sample CSV):
python3 quickstart_rapidapi.py

# Live (queries /v1/bdc/dispersion, /v1/bdc/loans, and /v1/sec/sox-weaknesses):
export RAPIDAPI_KEY="your-rapidapi-key"
python3 quickstart_rapidapi.py
```

---

## Full Datasets & One-Time Licenses

- **BDC Private Credit Index (Q3 2026):** `18,804` loans (`$285.3B` fair value; `$15.62B` marked `<85¢`), all `560` strictly same-date cross-BDC disputed pairs (`172 >= 500 bps`), distressed & PIK watchlists, `2026–2033` maturity wall, and a 6-tab Excel workbook with live formulas and row-level EDGAR accessions — **`$249` Software Slice**, **`$699` Analyst License**, or **`$1,999` Fund License** at https://stavice.com/research/bdc-private-credit/.
- **SEC-985 Debt Covenants, 2027 DISE / IFRS 18 & SOX 404 Dataset:** Full `985`-filer database with `981` CPA audit-firm / PCAOB ID tags, `39` active SOX 404 Material Weaknesses, `104` quantified 2027 DISE/IFRS 18 disclosures (`98` US + `6` IFRS), and `476` filers maturing `2026–2028` (`488` `<= 2028`) at https://stavice.com/data/debt-covenants/.
- **Questions, corporate invoices, or custom slices:** `inquiries@stavice.com`

---

## Non-AI-Training EULA & License

- **Code (`*.py`, `*.m`):** MIT License.
- **Data (sample CSV, JSON fixtures, and live API responses):** Licensed strictly for internal financial/commercial analysis and for citation with attribution to `"Stavice (stavice.com), Q3 2026 BDC Private Credit & SEC Intelligence Index"`.
  - No redistribution, syndication, or resale of the data, in whole or in part.
  - **No use as training, fine-tuning, grounding, synthetic-data generation, or evaluation data for AI or machine-learning models.**

Underlying facts originate from public SEC EDGAR filings; selection, normalization, borrower canonicalization, PCAOB audit-firm tagging, and dispersion calculations are Stavice's work.

---

## Disclaimer

This is empirical research on public SEC filings. It is not investment advice, a credit rating, a valuation opinion, or a recommendation to buy or sell any security. Marks reflect each BDC's own reported fair value at 30 September 2026 and may have changed since. Always verify against the original SEC filings before relying on any figure.

Built by Rounak Jain, who has passed Level II of the CFA Program and is a CA Final candidate (May 2027). CFA Institute does not endorse, promote or warrant the accuracy or quality of this work. CFA® and Chartered Financial Analyst® are trademarks owned by CFA Institute.
