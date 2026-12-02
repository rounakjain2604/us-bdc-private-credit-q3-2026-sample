// ============================================================================
// Stavice Institutional Desk Workflow 1:
// Excel Power Query — BDC Lender Exposure & Cross-BDC Mark Dispersion Refresh
// ============================================================================
// Endpoints:
//   GET /v1/bdc/loans       (18,804 Q3 2026 private credit debt positions, 40 BDCs)
//   GET /v1/bdc/dispersion  (560 same-date cross-BDC disputed pairs >= 100 bps)
//
// RapidAPI Hub:
//   https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api
// RapidAPI Host:
//   stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com
//
// Setup (Excel Desktop — Windows & macOS):
//   Data -> Get Data -> From Other Sources -> Blank Query -> Advanced Editor
//   Paste this entire script, replace RapidApiKey below, click Done -> Close & Load.
//
// License:
//   Code: MIT License.
//   Data: Internal financial/commercial analysis and attributed citation only;
//         no redistribution, resale, or AI/ML model training. Not investment advice.
// ============================================================================

let
    // ------------------------------------------------------------------------
    // 1. USER PARAMETERS (Edit here, or bind to Excel Power Query Parameters)
    // ------------------------------------------------------------------------
    RapidApiKey        = "PASTE_YOUR_RAPIDAPI_KEY_HERE",
    BdcTicker          = "OBDC",      // e.g. "OBDC", "ARCC", "BCRED", "BXSL", "FSK", or "" for all 40 BDCs
    Sector             = "Software",  // Substring match e.g. "Software", "Healthcare", or "" for all 12 sectors
    MinDispersionBps   = 100,         // Cross-BDC dispersion threshold in bps (API default: 100)
    MaxLoanPages       = 4,           // 250 rows/page cap (4 pages = 1,000 rows; protects BASIC 50 req/mo limit)
    MaxDispersionPages = 3,           // 3 pages = 750 rows (covers all 560 Q3 2026 same-date disputed pairs)

    // ------------------------------------------------------------------------
    // 2. API CONNECTION CONFIG & KEY VALIDATION
    // ------------------------------------------------------------------------
    RapidApiHost = "stavice-private-credit-bdc-and-sec-covenants-api.p.rapidapi.com",
    BaseUrl      = "https://" & RapidApiHost,
    CleanKey     = Text.Trim(RapidApiKey),

    ValidatedKey =
        if CleanKey = "" or CleanKey = "PASTE_YOUR_RAPIDAPI_KEY_HERE" then
            error Error.Record(
                "StaviceApiKeyMissing",
                "Paste your RapidAPI key into RapidApiKey at the top of the Advanced Editor script.",
                "Subscribe (BASIC $0/mo = 50 req/mo, PRO $29/mo = 1,500 req/mo, ULTRA $79/mo, MEGA $199/mo) at https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api"
            )
        else
            CleanKey,

    CleanBdc    = Text.Upper(Text.Trim(BdcTicker)),
    CleanSector = Text.Trim(Sector),

    // ------------------------------------------------------------------------
    // 3. HTTP HELPER WITH EXPLICIT 401 / 403 / 429 DIAGNOSTICS
    // ------------------------------------------------------------------------
    FetchJsonPage = (relativePath as text, queryParams as record) as record =>
        let
            RawResponse = Web.Contents(
                BaseUrl,
                [
                    RelativePath = relativePath,
                    Query = queryParams,
                    Headers = [
                        #"X-RapidAPI-Key"  = ValidatedKey,
                        #"X-RapidAPI-Host" = RapidApiHost,
                        Accept             = "application/json",
                        #"User-Agent"      = "stavice-excel-powerquery/1.0"
                    ],
                    ManualStatusHandling = {400, 401, 403, 404, 429, 500, 502, 503}
                ]
            ),
            Meta   = Value.Metadata(RawResponse),
            Status = Record.FieldOrDefault(Meta, "Response.Status", 500),
            Result =
                if Status = 200 then
                    Json.Document(RawResponse)
                else if Status = 401 or Status = 403 then
                    error Error.Record(
                        "StaviceApiUnauthorized (HTTP " & Text.From(Status) & ")",
                        "Your RapidAPI key was rejected or does not have an active subscription to Stavice Private Credit (BDC) & SEC Covenants API.",
                        "Verify X-RapidAPI-Key and subscribe at https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api | Raw: " & Text.Start(Text.FromBinary(RawResponse), 240)
                    )
                else if Status = 429 then
                    error Error.Record(
                        "StaviceApiQuotaExceeded (HTTP 429)",
                        "RapidAPI rate limit or monthly request quota exceeded. BASIC ($0/mo) has a hard limit of 50 requests/month.",
                        "Upgrade to PRO ($29/mo, 1,500 req/mo), ULTRA ($79/mo), or MEGA ($199/mo, 50,000 req/mo) at https://rapidapi.com/RounakJain--hBPXSL_f/api/stavice-private-credit-bdc-and-sec-covenants-api — or narrow BdcTicker/Sector and reduce MaxLoanPages."
                    )
                else
                    error Error.Record(
                        "StaviceApiHttpError (HTTP " & Text.From(Status) & ")",
                        "Unexpected HTTP " & Text.From(Status) & " from " & relativePath & ".",
                        Text.Start(Text.FromBinary(RawResponse), 300)
                    )
        in
            Result,

    // ------------------------------------------------------------------------
    // 4. PAGINATED FETCHER (API max limit = 250 rows per call)
    // ------------------------------------------------------------------------
    FetchAllPages = (relativePath as text, baseQuery as record, maxPages as number) as record =>
        let
            PageSize   = 250,
            FirstQuery = Record.Combine({baseQuery, [limit = Text.From(PageSize), offset = "0"]}),
            FirstPage  = FetchJsonPage(relativePath, FirstQuery),
            TotalRows  = Record.FieldOrDefault(FirstPage, "total", 0),
            AsOfDate   = Record.FieldOrDefault(FirstPage, "as_of", "2026-09-30"),
            FirstData  = Record.FieldOrDefault(FirstPage, "data", {}),
            PageCount  = if TotalRows <= PageSize then 1 else Number.Min({maxPages, Number.RoundUp(TotalRows / PageSize)}),
            ExtraData  =
                if PageCount <= 1 then
                    {}
                else
                    List.Combine(
                        List.Transform(
                            {1 .. PageCount - 1},
                            (pageIdx) =>
                                let
                                    NextQuery = Record.Combine({
                                        baseQuery,
                                        [limit = Text.From(PageSize), offset = Text.From(pageIdx * PageSize)]
                                    }),
                                    NextPage = FetchJsonPage(relativePath, NextQuery)
                                in
                                    Record.FieldOrDefault(NextPage, "data", {})
                        )
                    )
        in
            [
                as_of = AsOfDate,
                total = TotalRows,
                data  = List.Combine({FirstData, ExtraData})
            ],

    // ------------------------------------------------------------------------
    // 5. FETCH /v1/bdc/loans AND /v1/bdc/dispersion
    // ------------------------------------------------------------------------
    LoansQueryBase = Record.Combine({
        if CleanBdc <> "" then [bdc = CleanBdc] else [],
        if CleanSector <> "" then [sector = CleanSector] else []
    }),
    DispersionQueryBase = Record.Combine({
        [min_spread_bps = Text.From(MinDispersionBps)],
        if CleanSector <> "" then [sector = CleanSector] else []
    }),

    LoansPayload      = FetchAllPages("v1/bdc/loans", LoansQueryBase, MaxLoanPages),
    DispersionPayload = FetchAllPages("v1/bdc/dispersion", DispersionQueryBase, MaxDispersionPages),

    ReportingDateText = LoansPayload[as_of],
    ReportingDateVal  = try Date.FromText(ReportingDateText) otherwise #date(2026, 9, 30),

    // ------------------------------------------------------------------------
    // 6. SHAPE LOANS TABLE (Safe against empty results & sparse fields)
    // ------------------------------------------------------------------------
    LoanColumnNames = {
        "BDC_Ticker",
        "Canonical_Borrower",
        "Sector",
        "Seniority_Tier",
        "Reference_Rate",
        "Maturity_Year",
        "Spread_bps",
        "All_In_Coupon_Pct",
        "PIK_Active",
        "Fair_Value_USD_M",
        "FV_to_Cost_Pct",
        "Reporting_Date",
        "SEC_Accession"
    },

    LoansRawList = LoansPayload[data],
    LoansTable =
        if List.IsEmpty(LoansRawList) then
            #table(LoanColumnNames, {})
        else
            Table.FromRecords(
                List.Transform(
                    LoansRawList,
                    (r) =>
                        let
                            BdcCode = Text.From(Record.FieldOrDefault(r, "bdc", "")),
                            PikRaw  = Record.FieldOrDefault(r, "pik", 0),
                            AccRaw  = Record.FieldOrDefault(r, "accession", null)
                        in
                            [
                                BDC_Ticker         = BdcCode,
                                Canonical_Borrower = Record.FieldOrDefault(r, "cb", null),
                                Sector             = Record.FieldOrDefault(r, "sec", null),
                                Seniority_Tier     = Record.FieldOrDefault(r, "tier", null),
                                Reference_Rate     = Record.FieldOrDefault(r, "ref", null),
                                Maturity_Year      = Record.FieldOrDefault(r, "mat", null),
                                Spread_bps         = Record.FieldOrDefault(r, "sp", null),
                                All_In_Coupon_Pct  = Record.FieldOrDefault(r, "ai", null),
                                PIK_Active         = (PikRaw = 1 or PikRaw = true),
                                Fair_Value_USD_M   = Record.FieldOrDefault(r, "fv_m", null),
                                FV_to_Cost_Pct     = Record.FieldOrDefault(r, "mk", null),
                                Reporting_Date     = ReportingDateVal,
                                SEC_Accession      = if AccRaw <> null and Text.Trim(Text.From(AccRaw)) <> "" then Text.From(AccRaw) else "SEC EDGAR " & BdcCode & " 10-Q (" & ReportingDateText & ")"
                            ]
                )
            ),

    // ------------------------------------------------------------------------
    // 7. SHAPE DISPERSION TABLE & LEFT-JOIN ON (Canonical_Borrower, Seniority_Tier)
    // ------------------------------------------------------------------------
    DispColumnNames = {
        "Disp_Borrower",
        "Disp_Tier",
        "Cross_BDC_Holders",
        "Cross_BDC_Tracked_FV_M",
        "Peer_High_Mark_Pct",
        "Peer_High_BDC",
        "Peer_Low_Mark_Pct",
        "Peer_Low_BDC",
        "Mark_Dispersion_bps",
        "Peer_Marks_Breakdown"
    },

    DispRawList = DispersionPayload[data],
    DispersionTable =
        if List.IsEmpty(DispRawList) then
            #table(DispColumnNames, {})
        else
            Table.FromRecords(
                List.Transform(
                    DispRawList,
                    (d) => [
                        Disp_Borrower          = Record.FieldOrDefault(d, "borrower", null),
                        Disp_Tier              = Record.FieldOrDefault(d, "tier", null),
                        Cross_BDC_Holders      = Record.FieldOrDefault(d, "bdc_count", null),
                        Cross_BDC_Tracked_FV_M = Record.FieldOrDefault(d, "total_fv_m", null),
                        Peer_High_Mark_Pct     = Record.FieldOrDefault(d, "max_mark", null),
                        Peer_High_BDC          = Record.FieldOrDefault(d, "max_bdc", null),
                        Peer_Low_Mark_Pct      = Record.FieldOrDefault(d, "min_mark", null),
                        Peer_Low_BDC           = Record.FieldOrDefault(d, "min_bdc", null),
                        Mark_Dispersion_bps    = Record.FieldOrDefault(d, "spread_bps", null),
                        Peer_Marks_Breakdown   = Record.FieldOrDefault(d, "breakdown", null)
                    ]
                )
            ),

    JoinedTable = Table.NestedJoin(
        LoansTable,
        {"Canonical_Borrower", "Seniority_Tier"},
        DispersionTable,
        {"Disp_Borrower", "Disp_Tier"},
        "DispersionMatch",
        JoinKind.LeftOuter
    ),

    ExpandedTable = Table.ExpandTableColumn(
        JoinedTable,
        "DispersionMatch",
        {
            "Cross_BDC_Holders",
            "Cross_BDC_Tracked_FV_M",
            "Peer_High_Mark_Pct",
            "Peer_High_BDC",
            "Peer_Low_Mark_Pct",
            "Peer_Low_BDC",
            "Mark_Dispersion_bps",
            "Peer_Marks_Breakdown"
        }
    ),

    // Flag how far this BDC's mark sits below the highest peer mark (negative bps = carried below high peer)
    WithPeerGap = Table.AddColumn(
        ExpandedTable,
        "Mark_vs_Peer_High_bps",
        each
            if [FV_to_Cost_Pct] <> null and [Peer_High_Mark_Pct] <> null then
                Number.Round(([FV_to_Cost_Pct] - [Peer_High_Mark_Pct]) * 100, 0)
            else
                null,
        Int64.Type
    ),

    // ------------------------------------------------------------------------
    // 8. APPLY STRICT EXCEL DATA TYPES & SORT WIDEST DISPERSION FIRST
    // ------------------------------------------------------------------------
    TypedTable = Table.TransformColumnTypes(
        WithPeerGap,
        {
            {"BDC_Ticker",             type text},
            {"Canonical_Borrower",     type text},
            {"Sector",                 type text},
            {"Seniority_Tier",         type text},
            {"Reference_Rate",         type text},
            {"Maturity_Year",          Int64.Type},
            {"Spread_bps",             Int64.Type},
            {"All_In_Coupon_Pct",      type number},
            {"PIK_Active",             type logical},
            {"Fair_Value_USD_M",       type number},
            {"FV_to_Cost_Pct",         type number},
            {"Reporting_Date",         type date},
            {"SEC_Accession",          type text},
            {"Cross_BDC_Holders",      Int64.Type},
            {"Cross_BDC_Tracked_FV_M", type number},
            {"Peer_High_Mark_Pct",     type number},
            {"Peer_High_BDC",          type text},
            {"Peer_Low_Mark_Pct",      type number},
            {"Peer_Low_BDC",           type text},
            {"Mark_Dispersion_bps",    Int64.Type},
            {"Mark_vs_Peer_High_bps",  Int64.Type},
            {"Peer_Marks_Breakdown",   type text}
        }
    ),

    SortedTable = Table.Sort(
        TypedTable,
        {
            {"Mark_Dispersion_bps", Order.Descending},
            {"Fair_Value_USD_M",    Order.Descending}
        }
    )
in
    SortedTable
