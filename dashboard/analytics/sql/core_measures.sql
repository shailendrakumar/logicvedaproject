-- HarvestIQ Release 1.0: core measures supported by current clean transaction table
-- Run from project root with DuckDB CLI/Python. No raw PII is required.
CREATE OR REPLACE VIEW transactions AS
SELECT * FROM read_csv_auto('data/processed/transactions_dashboard.csv', header=true);

-- M01 / M02: procurement quantity and weighted purchase price
CREATE OR REPLACE TABLE result_procurement_monthly AS
SELECT strftime(try_cast(TXN_DATE AS DATE), '%Y-%m') AS month,
       SUM(QTY_QTL) AS procurement_qty_qtl,
       SUM(AMOUNT) AS purchase_value_rs,
       SUM(AMOUNT) / NULLIF(SUM(QTY_QTL), 0) AS weighted_purchase_price_rs_qtl
FROM transactions WHERE TYPE_CLEAN = 'Purchase'
GROUP BY 1 ORDER BY 1;

-- M04 / M05: sales quantity and weighted selling price
CREATE OR REPLACE TABLE result_sales_monthly AS
SELECT strftime(try_cast(TXN_DATE AS DATE), '%Y-%m') AS month,
       SUM(QTY_QTL) AS sales_qty_qtl,
       SUM(AMOUNT) AS sales_value_rs,
       SUM(AMOUNT) / NULLIF(SUM(QTY_QTL), 0) AS weighted_selling_price_rs_qtl
FROM transactions WHERE TYPE_CLEAN = 'Sale'
GROUP BY 1 ORDER BY 1;

-- M07: period-level value difference ONLY; not realised inventory gross margin
CREATE OR REPLACE TABLE result_period_value_difference AS
SELECT SUM(CASE WHEN TYPE_CLEAN='Sale' THEN AMOUNT ELSE 0 END) -
       SUM(CASE WHEN TYPE_CLEAN='Purchase' THEN AMOUNT ELSE 0 END) AS sales_minus_purchase_value_rs
FROM transactions;

-- M08: transaction-level purchase payment delay; missing payment dates remain NULL
CREATE OR REPLACE TABLE result_purchase_payment_delays AS
SELECT TXN_DATE, PAY_DATE, AMOUNT,
       date_diff('day', try_cast(TXN_DATE AS DATE), try_cast(PAY_DATE AS DATE)) AS payment_delay_days,
       CASE WHEN PAY_DATE IS NULL OR trim(CAST(PAY_DATE AS VARCHAR)) = '' THEN 'MISSING_PAYMENT_DATE'
            WHEN date_diff('day', try_cast(TXN_DATE AS DATE), try_cast(PAY_DATE AS DATE)) < 0 THEN 'NEGATIVE_DELAY_REVIEW'
            WHEN date_diff('day', try_cast(TXN_DATE AS DATE), try_cast(PAY_DATE AS DATE)) <= 7 THEN 'ON_TIME'
            ELSE 'LATE' END AS payment_status
FROM transactions WHERE TYPE_CLEAN='Purchase';

-- M09 / M10: monthly payment KPI table already produced by the project pipeline
CREATE OR REPLACE VIEW result_monthly_payment_kpis AS
SELECT MONTH, TOTAL_PAYMENTS, WITHIN_7_DAYS, WITHIN_7_DAYS_PCT, AVG_PAYMENT_DAYS
FROM read_csv_auto('data/processed/monthly_purchase_payment_performance.csv', header=true);

-- M12: village-level procurement quantity
CREATE OR REPLACE TABLE result_village_procurement AS
SELECT VILLAGE, strftime(try_cast(TXN_DATE AS DATE), '%Y-%m') AS month,
       SUM(QTY_QTL) AS procurement_qty_qtl
FROM transactions WHERE TYPE_CLEAN='Purchase'
GROUP BY 1,2 ORDER BY 1,2;

-- M03/M06 benchmark SQL intentionally not materialised: approved Agmarknet data + mapping rules absent.
-- M11 late-member list intentionally not materialised: PARTY_CODE is not in the privacy-safe dashboard table.
-- M13-M16 storage SQL intentionally not materialised: verified stock movement/allocation and lot links absent.
