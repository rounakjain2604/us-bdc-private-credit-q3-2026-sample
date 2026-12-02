# Workflow 1: Excel Power Query — BDC Lender Exposure & Mark Dispersion Refresh

Pull any US BDC's private credit portfolio directly into Excel, enriched with cross-BDC fair-value mark dispersion across all 40 tracked BDCs (`18,804` positions, `$285.3B` fair value, common reporting date **30 Sep 2026**). Re-run with one click (**Data → Refresh All**) whenever Stavice publishes the next quarterly filing drop (Q4 2026 10-K refresh scheduled for March 2027).

- **API Listing (RapidAPI Hub):** https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api
- **RapidAPI Host Header:** `stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com`
- **Live Endpoints Used:** `GET /v1/bdc/loans` + `GET /v1/bdc/dispersion`
- **Script File:** [`excel_power_query_bdc_lender_exposure.m`](./excel_power_query_bdc_lender_exposure.m)

---

## 5-Minute Analyst Setup

1. **Get your API key:** Subscribe to a plan on [RapidAPI Hub](https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api) (BASIC is `$0/mo` for testing) and copy your `X-RapidAPI-Key` from the **Endpoints** tab.
2. **Open a blank query in Excel:**
   - **Windows Excel:** `Data` → `Get Data` → `From Other Sources` → `Blank Query`
   - **macOS Excel (Microsoft 365):** `Data` → `Get Data (Power Query)` → `Blank Query`
3. **Open the Advanced Editor:** In the Power Query Editor ribbon, click **Home → Advanced Editor**.
4. **Paste the script:** Replace the default template with the full contents of `excel_power_query_bdc_lender_exposure.m`.
5. **Set your desk parameters** at the top of the script:
   - `RapidApiKey`: paste your `X-RapidAPI-Key`
   - `BdcTicker`: e.g. `"OBDC"`, `"ARCC"`, `"BCRED"`, `"BXSL"`, `"FSK"`, or `""` for all 40 BDCs
   - `Sector`: substring filter such as `"Software"`, `"Healthcare"`, `"Financial"`, or `""` for all 12 Stavice sectors
   - `MinDispersionBps`: default `100` (matches `/v1/bdc/dispersion` default)
   - `MaxLoanPages`: default `4` (caps pagination at `1,000` loans = 4 calls, protecting free-tier quotas)
6. **Load to sheet:** Click **Done**. If Excel prompts for credentials on `stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com`, choose **Anonymous** (authentication is passed via the `X-RapidAPI-Key` HTTP header). Click **Close & Load**.
7. **Quarterly refresh (Q4 2026 10-K drop):** When Q4 2026 10-K Schedules of Investments go live in March 2027, click **Data → Refresh All**. `Reporting_Date` updates automatically from the API's top-level `as_of` field.

### Expected First-Run Output (`OBDC` + `Software`, as of `30 Sep 2026`)
- **Total rows returned:** `101` OBDC Software & Technology debt positions
- **Cross-BDC disputed matches (`>= 100 bps`):** `35` positions enriched with peer marks (sorted widest dispersion first, surfacing credits such as `Pluralsight, LLC`, `Securonix, Inc.`, `Datavant`, `Cornerstone OnDemand`, and `Kaseya Inc.`)
- **RapidAPI requests consumed:** `2` calls total (`1` page of `/v1/bdc/loans` + `1` page of `/v1/bdc/dispersion`)

---

## RapidAPI Quota & Free-Tier Budgeting (`50 req/mo` on BASIC)

Both `/v1/bdc/loans` and `/v1/bdc/dispersion` return up to **`250` rows per request** (`limit=250`). Each Excel refresh consumes `ceil(loans_matched / 250) + ceil(dispersion_matched / 250)` calls:

| Preset (`BdcTicker` / `Sector`) | Matched Loans | Matched Dispersion | Calls / Refresh | Fits BASIC (`50 req/mo`)? |
|---|---:|---:|---:|---|
| `OBDC` / `Software` (default) | 101 | 172 | **2 calls** | Yes (25 refreshes/mo) |
| `ARCC` / `Software` | 263 | 172 | **3 calls** | Yes (16 refreshes/mo) |
| `OBDC` / `""` (all 12 sectors) | 404 | 560 | **5 calls** | Yes (10 refreshes/mo) |
| `ARCC` / `""` (all 12 sectors) | 1,064 | 560 | **8 calls** (`MaxLoanPages=5`, `MaxDispersionPages=3`) | Yes (6 refreshes/mo) |
| `""` / `""` (full 18,804-loan universe) | 18,804 | 560 | **79 calls** (`MaxLoanPages=76`, `MaxDispersionPages=3`) | No — use **PRO (`$29/mo`, 1,500 req/mo)**, **ULTRA (`$79/mo`)**, **MEGA (`$199/mo`, 50,000 req/mo)**, or the [one-time Licensed Excel Workbook](https://stavice.com/research/bdc-private-credit/) |

> **Tip:** Excel Power Query evaluates previews during editing. Avoid clicking Refresh repeatedly while tweaking downstream formulas; load to a staging sheet once and build PivotTables or `XLOOKUP` dashboards off that table.

---

## Output Field Dictionary

| Excel Column | Data Type | Live API Source | Description |
|---|---|---|---|
| `BDC_Ticker` | Text | `/v1/bdc/loans` → `bdc` | BDC ticker across the 40-BDC universe (`OBDC`, `ARCC`, `BCRED`, `BXSL`, `FSK`, etc.) |
| `Canonical_Borrower` | Text | `/v1/bdc/loans` → `cb` | Entity-resolved canonical borrower name normalized across all 40 BDC Schedules of Investments |
| `Sector` | Text | `/v1/bdc/loans` → `sec` | Stavice 12-sector classification (e.g., `Software & Technology`, `Healthcare & Pharma`) |
| `Seniority_Tier` | Text | `/v1/bdc/loans` → `tier` | Standardized facility seniority (`1L Senior Secured`, `1L Revolver / DDTL`, `2L Senior Secured`, `Subordinated / Mezzanine`, `Preferred / Hybrid Debt`) |
| `Reference_Rate` | Text | `/v1/bdc/loans` → `ref` | Base rate (`SOFR`, `EURIBOR`, `SONIA`, `Fixed`, `Other`) |
| `Maturity_Year` | Whole Number | `/v1/bdc/loans` → `mat` | Contractual maturity year (blank if perpetual or undisclosed) |
| `Spread_bps` | Whole Number | `/v1/bdc/loans` → `sp` | Stated contractual credit spread over reference rate in basis points |
| `All_In_Coupon_Pct` | Decimal | `/v1/bdc/loans` → `ai` | Reported all-in interest rate (%) where disclosed in XBRL |
| `PIK_Active` | True/False | `/v1/bdc/loans` → `pik` | `TRUE` if the position carries active Payment-in-Kind (PIK) interest (`pik = 1`) |
| `Fair_Value_USD_M` | Decimal | `/v1/bdc/loans` → `fv_m` | Reported fair value in USD millions |
| `FV_to_Cost_Pct` | Decimal | `/v1/bdc/loans` → `mk` | Reported fair value as a percentage of amortized cost (par where cost is undisclosed) |
| `Reporting_Date` | Date | Top-level `as_of` | Common SEC XBRL reporting date (**`2026-09-30`** / **30 Sep 2026** across all 40 BDCs) |
| `SEC_Accession` | Text | `accession` (if returned) / filing tag | Displays row-level `accession` if present in API response; in the compact v1.0 `/v1/bdc/loans` edge payload, tags `SEC EDGAR <BDC> 10-Q (2026-09-30)`. Row-by-row EDGAR accession numbers ship in the [Full Analyst / Fund Workbook](https://stavice.com/research/bdc-private-credit/) and on all `/v1/sec/*` endpoints. |
| `Cross_BDC_Holders` | Whole Number | `/v1/bdc/dispersion` → `bdc_count` | Number of BDCs holding the same borrower & seniority tier |
| `Cross_BDC_Tracked_FV_M` | Decimal | `/v1/bdc/dispersion` → `total_fv_m` | Combined fair value across all holding BDCs in USD millions |
| `Peer_High_Mark_Pct` | Decimal | `/v1/bdc/dispersion` → `max_mark` | Highest mark (%) reported among holding BDCs |
| `Peer_High_BDC` | Text | `/v1/bdc/dispersion` → `max_bdc` | Ticker of the BDC reporting the highest mark |
| `Peer_Low_Mark_Pct` | Decimal | `/v1/bdc/dispersion` → `min_mark` | Lowest mark (%) reported among holding BDCs |
| `Peer_Low_BDC` | Text | `/v1/bdc/dispersion` → `min_bdc` | Ticker of the BDC reporting the lowest mark |
| `Mark_Dispersion_bps` | Whole Number | `/v1/bdc/dispersion` → `spread_bps` | Cross-BDC mark disagreement (`(max_mark - min_mark) * 100`, in bps) |
| `Mark_vs_Peer_High_bps` | Whole Number | Computed in M | `(FV_to_Cost_Pct - Peer_High_Mark_Pct) * 100`. Negative values show how many bps below the highest peer this BDC carries the credit. |
| `Peer_Marks_Breakdown` | Text | `/v1/bdc/dispersion` → `breakdown` | Full peer mark string, e.g. `GSBD: 43.35%, ARCC: 42.00%, OBDC: 39.37%, OCIC: 39.19%, OTF: 39.04%, OCSL: 38.83%, TCPC: 38.15%, GBDC: 5.65%` |

---

## Troubleshooting

- **`StaviceApiKeyMissing`**: Replace `"PASTE_YOUR_RAPIDAPI_KEY_HERE"` with your key from RapidAPI Hub.
- **`StaviceApiUnauthorized (HTTP 401/403)`**: Your key is invalid or not subscribed to `stavice-private-credit-bdc-and-sec-covenants-api`. Confirm your active RapidAPI subscription and ensure `X-RapidAPI-Host` matches `stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com`.
- **`StaviceApiQuotaExceeded (HTTP 429)`**: You have hit the BASIC 50 req/mo limit or per-minute burst limit. Narrow `BdcTicker` / `Sector`, reduce `MaxLoanPages`, or upgrade on RapidAPI Hub (PRO `$29/mo`, ULTRA `$79/mo`, MEGA `$199/mo`).
- **Need all 18,804 loans offline with zero API calls?** License the 6-tab Excel workbook with live formulas and full row-level EDGAR accessions at [stavice.com/research/bdc-private-credit/](https://stavice.com/research/bdc-private-credit/) (`$249` Software Slice / `$699` Analyst / `$1,999` Fund).

---

## License & Disclaimer

Power Query M script: MIT License. Underlying Stavice API data: licensed strictly for internal financial/commercial analysis and attributed citation to `Stavice (stavice.com)`; **no redistribution, resale, or use as training, fine-tuning, or evaluation data for AI/ML models**. Empirical research on public SEC filings; not investment advice, a credit rating, or a valuation opinion.

Built by Rounak Jain, who has passed Level II of the CFA Program and is a CA Final candidate (May 2027). CFA Institute does not endorse, promote, or warrant the accuracy or quality of this work. CFA® and Chartered Financial Analyst® are trademarks owned by CFA Institute.
