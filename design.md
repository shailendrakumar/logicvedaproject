# HarvestIQ | Procurement and market analytics

Girna Valley Farmer Producer Company Ltd. · Release 1.0 · Team 6

**Decision for the board.** For each member and month, show the price paid for onion alongside the same day's Lasalgaon price for the same grade. Show how much volume has a valid comparison. A missing price must never look like a zero gap.

**Approval record.** The team contact sent Technical Design v1.0 in LogicVeda under Client → Your design document for approval on 18 December 2026 at 6:24 pm. The CEO approved **the first working slice only** in that thread at 6:24 pm. The team acknowledged the limit at 6:27 pm. This record supersedes the planned 19 December date and pending status in Appendix E. This repository summary includes proposed implementation details for review. No subsequent build is authorised.

## Data flow

1. **Inputs** — Preserve the monthly CSVs from December 2025 through November 2026 and dated Agmarknet onion price and arrivals downloads. Record checksums and file counts.
2. **Cleaning** — Read all fields as strings, identify repeats and tests, resolve member codes privately, standardise units and labels, validate, reconcile and write code-only Parquet.
3. **Output tables** — DuckDB SQL builds dimensions, transactions, daily quotes, match exceptions and storage movements. Streamlit and both reports use the same SQL measures.

## First demonstration and stop point

Proposed sample: March 2026, the month illustrated in BRD Annexure B. Reconcile its 427 source records, show exceptions and weighted purchase and sale prices in a small Streamlit view, then trace one figure to its contributing rows. Present run instructions, sample output and checks to the client. Record written permission before expanding.

The BRD §13 target for 22 December includes all twelve files reconciled and one month of market joins. Submitted design §12.2 describes one sample file. Ask the client to confirm the larger scope before implementing it. The remaining sections specify the release design.

### Source inventory

Read-only CSV record counts, excluding headers, in file order. These are intake counts, before exclusions.

| Dec 25 | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov 26 | Total |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|252|327|327|427|371|422|371|334|268|221|197|230|3,747|

Comparing all 17 original fields gives 49 occurrences beyond the first identical record. MARKET is blank on 792 rows. These groups may overlap. Neither count is a final rejection total.

## Row accounting and checks · R1–R5, R11

Assign each CSV record a key of file checksum and record ordinal before transforming it. Process files in month order. Record exactly one outcome per key, retaining all applicable reason codes separately. For every file enforce **received = unchanged + corrected + set aside**. Only the first two feed transactions. Count distinct keys per reason. Retain a link to the first occurrence for repeats.

| Fields | Test and response |
|---|---|
| TXN_NO, TYPE | Set aside exact repeats across all original fields and TEST or Demo records. Flag reused numbers with different contents for review. Hold missing IDs or unknown types. Map Purchase, PUR, Kharedi and Sale, Vikri case-insensitively. |
| TXN_DATE, PAY_DATE | Parse ISO, day-first numeric and English short-month dates explicitly. Hold impossible or out-of-period transactions and flag file-month differences. Separate blank, malformed and pre-purchase payments. Allow valid payments after month end. |
| PARTY_CODE, PARTY_NAME, MOBILE, VILLAGE | Check code consistency, inspect names only for test markers, validate mobile format before unique matching and map villages to a controlled list. Flag missing or ambiguous codes and unknown villages. Retain otherwise valid purchases in totals. Exclude unresolved identities from member detail and report their count. |
| VARIETY, GRADE | Map Red, Lal and Kharif Red to Red. Map Rabi, Garva, Summer, Unhal and Unhali to Rabi. Strip grade suffixes. A includes Super, Gola and 55mm+, B includes Golta and Medium, C includes Chhatan, Golti and Small. Flag unknown categories and withhold affected comparisons. |
| QTY, UNIT, RATE | Require positive finite decimals. Keep qtl, divide kg by 100, multiply sacks by kg per sack divided by 100. Use the decision log for exceptions. Multiply rates below 100 by 100. Hold unresolved units, weights or rates. |
| AMOUNT | Compare to standard quantity × standard rate rounded to paise. Use the computed value for a missing or discrepant amount and list the correction and delta where available. Preserve the original in raw storage. |
| MARKET, CHAWL_NO, REMARKS | Interpret purchase centres separately from sale venues. Flag blank or unrecognised locations. Normalise C1 through C4 and Chawl-4 style labels. Flag invalid sheds. Check remarks for tests and explicit sack weights privately. Route contradictory weights to review. |

Raw client files remain outside Git. Resolve identity in memory before writing anything. Discard names, phones and free text from derived data, exceptions, logs and screenshots. Use record keys for unresolved cases. Run Pandera checks every time. Classify expected exceptions before checking clean outputs. Stop publication on schema drift, failed invariants, join multiplication or unreconciled counts. Report the file, rule and count without raw values.

## SQL model · R6–R10

| Relation | Grain and purpose |
|---|---|
| intake, row_outcome, issue | One record per file, per source key and per key/rule respectively. Store versions, counts, disposition and reasons. |
| member, village, centre, market, calendar | One row per code or calendar day. Members carry codes only. Keep the transaction village and centre on each purchase. Calendar supplies month and ISO week. |
| txn | One accepted source key with transaction number, date, type, member and location keys, variety, grade, qtl, INR/qtl, INR, payment date and shed. |
| daily_quote, daily_arrival | One quote per market, mapped variety and date after approved grade selection. Store min, modal, max and source key. Keep arrivals at their reported grain to prevent repeated market totals. |
| comparison | Left join one benchmark per transaction by market, date and approved variety mapping. Keep price band, gap and match status. Reject ambiguous matches. |
| storage_move | One lot, event, date and shed allocation per row. Record input, loss, sale or balance with observed or estimated status. Keep allocations out of transaction sums. |

Use [Agmarknet](https://agmarknet.gov.in/) price and arrivals reports for Maharashtra onion, Lasalgaon and Pimpalgaon Baswant. Download monthly from 1 December 2025 through 30 November 2026. Cross-check prices against data.gov.in Variety-wise Daily Market Prices. Record exact URL, filters, download date, checksum, units, market IDs, alias decisions and source per day. Keep original public downloads or a retrieval script and checksums. Never edit them manually.

Check positive minimum ≤ modal ≤ maximum in INR/qtl, nonnegative arrivals and unique quote keys. Convert tonnes to qtl × 10. Compare the calendar against each market separately for prices and arrivals. List missing days, confirmed closures, missing varieties and ambiguous quotes separately. No carry-forward. Obtain agreement on multiple public varieties or grades before choosing a series.

## Measures · R12–R20

Define once in DuckDB views. Use decimal arithmetic, round only for display and show unavailable for zero denominators. Group by date, month, variety and grade as applicable.

| Board question | Calculation |
|---|---|
| What did members receive? | Sum purchase INR divided by purchased qtl. Compute sale price analogously. Show purchased qtl by village and month. |
| How far from market? | For matched rows let V be total value, Q total qtl and B the sum of qtl × selected daily price. Gap = (V − B) / Q in INR/qtl and 100 × (V − B) / B in percent. Positive means above market. Show matched and total volume together. Apply the same calculation separately to sales. |
| What was the monthly margin? | Monthly sales INR less monthly purchases INR, divided by sold qtl for the unit measure. Label this a period spread. Stock movements can separate purchases from sales across months. Realised margin requires agreed lot costing. |
| Were payments timely? | Calendar days = paid date − purchase date. Days 0–7 inclusive are timely. Group by purchase month and centre. Proposed share = timely purchases / all accepted purchases. Break out unpaid, invalid dates and still within term at the stated cutoff. |
| When did arrivals peak? | Sum Lasalgaon arrivals by ISO week alongside mean available daily modal price for the selected series. Display days observed. |
| Did storage pay? | For each Rabi lot compare actual stored-sale proceeds with original qtl × mean available Lasalgaon modal price in the purchase month. Deduct storage cost. Model remaining qtl as input × 0.96^months and cost as ₹35 × opening qtl summed over months, pending confirmation. When modelling proceeds use surviving qtl × exit rate. Actual sale weight already reflects loss, so never deduct it twice. |

For each shed and month show opening + receipts − sales − weight loss = closing qtl. Reconcile allocations back to the original lot. Report unmatched exits and unknown opening balances separately. Suppress unsupported returns and absolute closing stock until the opening stock and lot links are known.

**Hand check with synthetic data.** A grade A purchase of 10 Deola Gonya at ₹12/kg is 4.5 qtl at ₹1,200/qtl, worth ₹5,400. At a same-day maximum of ₹1,250 the gap is −₹50/qtl or −4%. Payment on day seven qualifies. Day eight goes on the late list.

## Board outputs and acceptance · R21–R23

Use simple English, stacked cards and filters for month, variety, grade and centre. Keep unmatched counts beside comparisons. Show sales without a centre separately. Test at 360 px width and require the first usable view in under five seconds on an ordinary laptop over a hotspot. Query pre-aggregated views and cache by input version.

* **Monthly board summary** — Month and accountant, then Red and Rabi (Unhali) rows with bought qtl, average paid, sold qtl, average sold and closing stock. Include CEO and Chairman sign-off spaces.
* **Members paid late** — Month and centre, then serial number, member code, purchase date, amount, paid on and days for valid delays above seven. Include accountant sign-off. Keep unpaid exceptions separate.
* **Yearly board and NABARD view** — Monthly member-code comparisons, coverage, payment performance and storage results. Trace each finding in the six-page maximum report to a named view, filters and run ID. The quality note lists issues, treatments, affected counts, units, sources and gaps.

Use Python 3.11+, pandas, Pandera, DuckDB over Parquet and Streamlit. Proposed rebuild command `docker compose run --rm pipeline` takes pinned dependencies and read-only input snapshots. This is a design target. GitHub Actions should test every rule and measure on synthetic fixtures in each reviewed pull request.

Before release, compare two clean builds by sorted table hashes and counts. Trace every purchase to one quote or a reason. Hand-check one member-week, one month of payments by centre and one shed-month line by line. Scan outputs for personal data. Record the 5 January UAT findings and retest the client's five walkthrough cases. Release v1.0.0 with tagged source, dashboard URL, twelve run logs, quality note, design, findings, release notes and a demo of at most eight minutes. Forecasting remains outside this release.

## Evidence

LogicVeda Team 6 Brief and Client threads, BRD LV/DEL/BRD/2026-151 v1.0 §§7–16 and Annexure A, GirnaFPC_report_formats.pdf, public data guide LV/DEL/NOTE/2026-151, the supplied transaction archive and submitted Technical Design v1.0 §§6 and 12 and Appendices B–E. See [decision log](docs/decision-log.md) and [team ownership](docs/team-ownership.md).
