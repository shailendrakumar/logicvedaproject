import duckdb

con = duckdb.connect(
    "data/clean/harvestiq.duckdb",
    read_only=True
)

tables = [
    "analytics_daily_transactions",
    "analytics_market_transactions",
    "analytics_variety_transactions",
    "analytics_grade_transactions",
]

failures = 0

try:
    print("\n========== ANALYTICS RECONCILIATION AUDIT ==========")

    source = con.execute("""
        SELECT
            COUNT(*) AS ROWS,
            SUM(QTY_QTL) AS QTY,
            SUM(CALCULATED_AMOUNT) AS VALUE
        FROM fact_transactions
    """).fetchone()

    print("\nFACT TABLE TOTALS")
    print("Rows:", source[0])
    print("Quantity:", source[1])
    print("Calculated value:", source[2])

    for table in tables:
        result = con.execute(f"""
            SELECT
                SUM(TRANSACTION_COUNT),
                SUM(TOTAL_QTY_QTL),
                SUM(CALCULATED_VALUE)
            FROM {table}
        """).fetchone()

        rows_ok = result[0] == source[0]
        qty_ok = abs(result[1] - source[1]) < 0.001
        value_ok = abs(result[2] - source[2]) < 0.01

        passed = rows_ok and qty_ok and value_ok

        print(f"\n{table}")
        print("Rows:", result[0])
        print("Quantity:", result[1])
        print("Calculated value:", result[2])
        print("RESULT:", "PASS" if passed else "FAIL")

        if not passed:
            failures += 1

    print("\n========== FINAL RESULT ==========")
    print("Failed analytics checks:", failures)
    print("OVERALL:", "PASS" if failures == 0 else "FAIL")

finally:
    con.close()
