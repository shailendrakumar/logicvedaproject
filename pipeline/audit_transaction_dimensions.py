import duckdb

DB_PATH = "data/clean/harvestiq.duckdb"

con = duckdb.connect(DB_PATH, read_only=True)

dimensions = [
    ("dim_market", "MARKET_ID", "SOURCE_MARKET", "MARKET"),
    ("dim_variety", "VARIETY_ID", "SOURCE_VARIETY", "VARIETY"),
    ("dim_grade", "GRADE_ID", "SOURCE_GRADE", "GRADE"),
    (
        "dim_transaction_type",
        "TRANSACTION_TYPE_ID",
        "SOURCE_TRANSACTION_TYPE",
        "TRANSACTION_TYPE",
    ),
]

failures = 0

try:
    print("\n========== DIMENSION AUDIT ==========")

    for table, id_col, value_col, source_col in dimensions:
        source = con.execute(f"""
            SELECT COUNT(DISTINCT TRIM({source_col}))
            FROM transactions_clean
            WHERE {source_col} IS NOT NULL
              AND TRIM({source_col}) <> ''
        """).fetchone()[0]

        target = con.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        null_ids = con.execute(
            f"SELECT COUNT(*) FROM {table} WHERE {id_col} IS NULL"
        ).fetchone()[0]

        duplicate_ids = con.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT {id_col}
                FROM {table}
                GROUP BY {id_col}
                HAVING COUNT(*) > 1
            )
        """).fetchone()[0]

        duplicate_values = con.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT {value_col}
                FROM {table}
                GROUP BY {value_col}
                HAVING COUNT(*) > 1
            )
        """).fetchone()[0]

        missing = con.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT DISTINCT TRIM({source_col}) AS VALUE
                FROM transactions_clean
                WHERE {source_col} IS NOT NULL
                  AND TRIM({source_col}) <> ''
                EXCEPT
                SELECT {value_col} FROM {table}
            )
        """).fetchone()[0]

        extra = con.execute(f"""
            SELECT COUNT(*) FROM (
                SELECT {value_col} FROM {table}
                EXCEPT
                SELECT DISTINCT TRIM({source_col})
                FROM transactions_clean
                WHERE {source_col} IS NOT NULL
                  AND TRIM({source_col}) <> ''
            )
        """).fetchone()[0]

        passed = (
            source == target
            and null_ids == 0
            and duplicate_ids == 0
            and duplicate_values == 0
            and missing == 0
            and extra == 0
        )

        print(f"\n{table}")
        print(f"Source distinct values: {source}")
        print(f"Dimension rows: {target}")
        print(f"Null IDs: {null_ids}")
        print(f"Duplicate IDs: {duplicate_ids}")
        print(f"Duplicate values: {duplicate_values}")
        print(f"Missing source values: {missing}")
        print(f"Extra dimension values: {extra}")
        print("RESULT:", "PASS" if passed else "FAIL")

        if not passed:
            failures += 1

    print("\n========== CALENDAR AUDIT ==========")

    calendar = con.execute("""
        SELECT
            COUNT(*) AS TOTAL_ROWS,
            COUNT(DISTINCT DATE_KEY) AS DISTINCT_DATES,
            COUNT(*) FILTER (WHERE DATE_KEY IS NULL) AS NULL_DATES,
            MIN(DATE_KEY) AS FIRST_DATE,
            MAX(DATE_KEY) AS LAST_DATE,
            DATE_DIFF('day', MIN(DATE_KEY), MAX(DATE_KEY)) + 1
                AS EXPECTED_DAYS
        FROM dim_calendar
    """).fetchone()

    print("Total rows:", calendar[0])
    print("Distinct dates:", calendar[1])
    print("Null dates:", calendar[2])
    print("First date:", calendar[3])
    print("Last date:", calendar[4])
    print("Expected continuous days:", calendar[5])

    calendar_pass = (
        calendar[0] == calendar[1]
        and calendar[1] == calendar[5]
        and calendar[2] == 0
    )

    print("RESULT:", "PASS" if calendar_pass else "FAIL")

    if not calendar_pass:
        failures += 1

    print("\n========== FINAL AUDIT RESULT ==========")
    print("Failed checks:", failures)
    print("OVERALL:", "PASS" if failures == 0 else "FAIL")

finally:
    con.close()
