import duckdb

DB_PATH = "data/clean/harvestiq.duckdb"


def main():
    con = duckdb.connect(DB_PATH)

    try:
        print("\n========== BUILDING ANALYTICS TABLES ==========")

        con.execute("""
            CREATE OR REPLACE TABLE analytics_daily_transactions AS
            SELECT
                DATE_KEY,
                SOURCE_TYPE,
                COUNT(*) AS TRANSACTION_COUNT,
                SUM(QTY_QTL) AS TOTAL_QTY_QTL,
                SUM(CALCULATED_AMOUNT) AS CALCULATED_VALUE,
                SUM(SOURCE_AMOUNT) AS SOURCE_VALUE,
                COUNT(*) FILTER (
                    WHERE AMOUNT_MISMATCH = TRUE
                ) AS AMOUNT_MISMATCH_COUNT
            FROM fact_transactions
            GROUP BY DATE_KEY, SOURCE_TYPE
        """)

        con.execute("""
            CREATE OR REPLACE TABLE analytics_market_transactions AS
            SELECT
                MARKET_ID,
                SOURCE_TYPE,
                COUNT(*) AS TRANSACTION_COUNT,
                SUM(QTY_QTL) AS TOTAL_QTY_QTL,
                SUM(CALCULATED_AMOUNT) AS CALCULATED_VALUE
            FROM fact_transactions
            GROUP BY MARKET_ID, SOURCE_TYPE
        """)

        con.execute("""
            CREATE OR REPLACE TABLE analytics_variety_transactions AS
            SELECT
                VARIETY_ID,
                SOURCE_TYPE,
                COUNT(*) AS TRANSACTION_COUNT,
                SUM(QTY_QTL) AS TOTAL_QTY_QTL,
                SUM(CALCULATED_AMOUNT) AS CALCULATED_VALUE
            FROM fact_transactions
            GROUP BY VARIETY_ID, SOURCE_TYPE
        """)

        con.execute("""
            CREATE OR REPLACE TABLE analytics_grade_transactions AS
            SELECT
                GRADE_ID,
                SOURCE_TYPE,
                COUNT(*) AS TRANSACTION_COUNT,
                SUM(QTY_QTL) AS TOTAL_QTY_QTL,
                SUM(CALCULATED_AMOUNT) AS CALCULATED_VALUE
            FROM fact_transactions
            GROUP BY GRADE_ID, SOURCE_TYPE
        """)

        tables = [
            "analytics_daily_transactions",
            "analytics_market_transactions",
            "analytics_variety_transactions",
            "analytics_grade_transactions",
        ]

        print("\n========== ANALYTICS TABLE COUNTS ==========")

        for table in tables:
            count = con.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count}")

        print("\n========== ANALYTICS BUILD COMPLETE ==========")

    finally:
        con.close()


if __name__ == "__main__":
    main()
