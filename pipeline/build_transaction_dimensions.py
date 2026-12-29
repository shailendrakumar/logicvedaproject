from pathlib import Path

import duckdb


DB_PATH = "data/clean/harvestiq.duckdb"


def main():
    con = duckdb.connect(DB_PATH)

    try:
        print("\n========== BUILDING DIMENSION TABLES ==========")

        # 1. Market dimension
        con.execute("""
            CREATE OR REPLACE TABLE dim_market AS
            SELECT
                ROW_NUMBER() OVER (ORDER BY MARKET) AS MARKET_ID,
                MARKET AS SOURCE_MARKET
            FROM (
                SELECT DISTINCT TRIM(MARKET) AS MARKET
                FROM transactions_clean
                WHERE MARKET IS NOT NULL
                  AND TRIM(MARKET) <> ''
            )
        """)

        # 2. Variety dimension
        con.execute("""
            CREATE OR REPLACE TABLE dim_variety AS
            SELECT
                ROW_NUMBER() OVER (ORDER BY VARIETY) AS VARIETY_ID,
                VARIETY AS SOURCE_VARIETY
            FROM (
                SELECT DISTINCT TRIM(VARIETY) AS VARIETY
                FROM transactions_clean
                WHERE VARIETY IS NOT NULL
                  AND TRIM(VARIETY) <> ''
            )
        """)

        # 3. Grade dimension
        con.execute("""
            CREATE OR REPLACE TABLE dim_grade AS
            SELECT
                ROW_NUMBER() OVER (ORDER BY GRADE) AS GRADE_ID,
                GRADE AS SOURCE_GRADE
            FROM (
                SELECT DISTINCT TRIM(GRADE) AS GRADE
                FROM transactions_clean
                WHERE GRADE IS NOT NULL
                  AND TRIM(GRADE) <> ''
            )
        """)

        # 4. Transaction type dimension
        # Business category mapping is intentionally pending.
        con.execute("""
            CREATE OR REPLACE TABLE dim_transaction_type AS
            SELECT
                ROW_NUMBER() OVER (ORDER BY TRANSACTION_TYPE)
                    AS TRANSACTION_TYPE_ID,
                TRANSACTION_TYPE AS SOURCE_TRANSACTION_TYPE,
                'PENDING_CLIENT_CONFIRMATION' AS CATEGORY_STATUS
            FROM (
                SELECT DISTINCT TRIM(TRANSACTION_TYPE)
                    AS TRANSACTION_TYPE
                FROM transactions_clean
                WHERE TRANSACTION_TYPE IS NOT NULL
                  AND TRIM(TRANSACTION_TYPE) <> ''
            )
        """)

        # 5. Calendar dimension
        con.execute("""
            CREATE OR REPLACE TABLE dim_calendar AS
            SELECT
                CAST(calendar_date AS DATE) AS DATE_KEY,
                EXTRACT(DAY FROM calendar_date)::INTEGER AS DAY,
                EXTRACT(MONTH FROM calendar_date)::INTEGER AS MONTH,
                STRFTIME(calendar_date, '%B') AS MONTH_NAME,
                EXTRACT(QUARTER FROM calendar_date)::INTEGER AS QUARTER,
                EXTRACT(YEAR FROM calendar_date)::INTEGER AS YEAR,
                STRFTIME(calendar_date, '%Y-%m') AS YEAR_MONTH
            FROM GENERATE_SERIES(
                (SELECT MIN(TXN_DATE) FROM transactions_clean),
                (SELECT MAX(TXN_DATE) FROM transactions_clean),
                INTERVAL 1 DAY
            ) AS dates(calendar_date)
        """)

        tables = [
            "dim_market",
            "dim_variety",
            "dim_grade",
            "dim_transaction_type",
            "dim_calendar",
        ]

        print("\n========== DIMENSION TABLE COUNTS ==========")

        for table in tables:
            count = con.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            print(f"{table}: {count}")

        print("\n========== DIMENSION BUILD COMPLETE ==========")

    finally:
        con.close()


if __name__ == "__main__":
    main()
