# HarvestIQ — Client Measures & SQL Deliverable

**Task:** Client measures computed: price paid and received against market price, margins, payment delays, and BRD-specific analysis.
**Prepared:** 1 January 2027
**Basis:** HarvestIQ Technical Design Document v1.0 and current privacy-safe processed tables.

## What is included
- `measure_inventory.csv`: all 17 measures identified in BRD sections 6.2–6.8, required columns, source and status.
- `sql/core_measures.sql`: DuckDB SQL for measures supported by the current clean transaction dataset.
- `results/`: monthly procurement, monthly sales, monthly payment KPIs, village procurement and validation checks.

## Important status distinction
**Implemented from available data:** procurement quantity, weighted purchase price, sales quantity, weighted selling price, period-level sales-minus-purchase value difference, aggregate purchase payment delay/on-time/average delay, and village procurement.

**Blocked pending inputs/rules:** purchase/sale benchmark gaps (Agmarknet daily dataset and matching rules), member-level late payments (member code absent from privacy-safe dashboard table), storage inflow/outflow, storage loss/cost/return (verified stock movement, allocation basis and lot matching absent), and market arrivals/price trends (Agmarknet data absent).

The aggregate sales-minus-purchase value is **not** labelled realised gross margin because there is no approved purchase-to-sale lot/cost matching method. Storage assumptions (4% monthly loss; ₹35/Qtl/month) remain provisional. No benchmark or storage values have been fabricated.

## Clean table column check
Current `transactions_dashboard.csv` fields: `TXN_DATE, TYPE_CLEAN, VILLAGE, VARIETY, GRADE_CLEAN, QTY_QTL, RATE_QTL, AMOUNT, PAY_DATE, MARKET, CHAWL_NO, SOURCE_FILE`. It does not contain `PARTY_CODE`, member names or mobile numbers. This is appropriate for the general dashboard but means member-specific late-payment output must use a separate restricted table.

## Submission checklist
1. Attach `measure_inventory.csv` and `sql/core_measures.sql` as the task evidence.
2. Attach the result CSVs and `validation_checks.csv`.
3. Keep benchmark and storage measures marked pending until source data/rules arrive.
4. Do not mark the overall client-measures task fully complete if the mentor expects every BRD measure to have numeric results; report the blocked measures transparently.
