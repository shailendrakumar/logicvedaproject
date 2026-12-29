import duckdb

con = duckdb.connect(
    "data/clean/harvestiq.duckdb",
    read_only=True
)

checks = {}

try:
    print("\n========== FACT TABLE AUDIT ==========")

    checks["source_count"] = con.execute("""
        SELECT COUNT(*) FROM transactions_clean
    """).fetchone()[0]

    checks["fact_count"] = con.execute("""
        SELECT COUNT(*) FROM fact_transactions
    """).fetchone()[0]

    checks["duplicate_refs"] = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT ROW_REF
            FROM fact_transactions
            GROUP BY ROW_REF
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]

    checks["missing_source_refs"] = con.execute("""
        SELECT COUNT(*)
        FROM transactions_clean s
        LEFT JOIN fact_transactions f USING (ROW_REF)
        WHERE f.ROW_REF IS NULL
    """).fetchone()[0]

    checks["extra_fact_refs"] = con.execute("""
        SELECT COUNT(*)
        FROM fact_transactions f
        LEFT JOIN transactions_clean s USING (ROW_REF)
        WHERE s.ROW_REF IS NULL
    """).fetchone()[0]

    checks["value_mismatches"] = con.execute("""
        SELECT COUNT(*)
        FROM transactions_clean s
        JOIN fact_transactions f USING (ROW_REF)
        WHERE
            s.QTY_QTL IS DISTINCT FROM f.QTY_QTL
            OR s.RATE_QTL IS DISTINCT FROM f.RATE_QTL
            OR s.SOURCE_AMOUNT IS DISTINCT FROM f.SOURCE_AMOUNT
            OR s.CALCULATED_AMOUNT IS DISTINCT FROM f.CALCULATED_AMOUNT
            OR s.AMOUNT_MISMATCH IS DISTINCT FROM f.AMOUNT_MISMATCH
    """).fetchone()[0]

    checks["invalid_calendar_keys"] = con.execute("""
        SELECT COUNT(*)
        FROM fact_transactions f
        LEFT JOIN dim_calendar d
            ON f.DATE_KEY = d.DATE_KEY
        WHERE f.DATE_KEY IS NOT NULL
          AND d.DATE_KEY IS NULL
    """).fetchone()[0]

    checks["invalid_market_keys"] = con.execute("""
        SELECT COUNT(*)
        FROM fact_transactions f
        LEFT JOIN dim_market d
            ON f.MARKET_ID = d.MARKET_ID
        WHERE f.MARKET_ID IS NOT NULL
          AND d.MARKET_ID IS NULL
    """).fetchone()[0]

    checks["invalid_variety_keys"] = con.execute("""
        SELECT COUNT(*)
        FROM fact_transactions f
        LEFT JOIN dim_variety d
            ON f.VARIETY_ID = d.VARIETY_ID
        WHERE f.VARIETY_ID IS NOT NULL
          AND d.VARIETY_ID IS NULL
    """).fetchone()[0]

    checks["invalid_grade_keys"] = con.execute("""
        SELECT COUNT(*)
        FROM fact_transactions f
        LEFT JOIN dim_grade d
            ON f.GRADE_ID = d.GRADE_ID
        WHERE f.GRADE_ID IS NOT NULL
          AND d.GRADE_ID IS NULL
    """).fetchone()[0]

    checks["invalid_type_keys"] = con.execute("""
        SELECT COUNT(*)
        FROM fact_transactions f
        LEFT JOIN dim_transaction_type d
            ON f.TRANSACTION_TYPE_ID = d.TRANSACTION_TYPE_ID
        WHERE f.TRANSACTION_TYPE_ID IS NOT NULL
          AND d.TRANSACTION_TYPE_ID IS NULL
    """).fetchone()[0]

    for name, value in checks.items():
        print(f"{name}: {value}")

    passed = (
        checks["source_count"] == checks["fact_count"]
        and checks["duplicate_refs"] == 0
        and checks["missing_source_refs"] == 0
        and checks["extra_fact_refs"] == 0
        and checks["value_mismatches"] == 0
        and all(
            checks[k] == 0
            for k in [
                "invalid_calendar_keys",
                "invalid_market_keys",
                "invalid_variety_keys",
                "invalid_grade_keys",
                "invalid_type_keys",
            ]
        )
    )

    print("\nOVERALL:", "PASS" if passed else "FAIL")

finally:
    con.close()
