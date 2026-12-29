import duckdb

DB_PATH = "data/clean/harvestiq.duckdb"


def main():
    con = duckdb.connect(DB_PATH)

    try:
        print("\n========== BUILDING PAYMENT ANALYTICS ==========")

        con.execute("""
            CREATE OR REPLACE TABLE transaction_payment_analysis AS
            WITH payment_data AS (
                SELECT
                    ROW_REF,
                    TXN_NO,
                    SOURCE_TYPE,
                    DATE_KEY AS TXN_DATE,
                    PAY_DATE,
                    CASE
                        WHEN PAY_DATE IS NULL THEN NULL
                        ELSE DATE_DIFF('day', DATE_KEY, PAY_DATE)
                    END AS PAYMENT_DELAY_DAYS
                FROM fact_transactions
            )
            SELECT
                *,
                CASE
                    WHEN PAY_DATE IS NULL
                        THEN 'MISSING_PAYMENT_DATE'
                    WHEN PAYMENT_DELAY_DAYS < 0
                        THEN 'PAYMENT_BEFORE_TRANSACTION'
                    WHEN PAYMENT_DELAY_DAYS <= 7
                        THEN 'ON_TIME'
                    ELSE 'LATE'
                END AS PAYMENT_STATUS
            FROM payment_data
        """)

        con.execute("""
            CREATE OR REPLACE TABLE analytics_payment_delays AS
            SELECT
                SOURCE_TYPE,
                PAYMENT_STATUS,
                COUNT(*) AS TRANSACTION_COUNT,
                AVG(PAYMENT_DELAY_DAYS) AS AVG_DELAY_DAYS,
                MAX(PAYMENT_DELAY_DAYS) AS MAX_DELAY_DAYS
            FROM transaction_payment_analysis
            GROUP BY SOURCE_TYPE, PAYMENT_STATUS
        """)

        print("\n========== PAYMENT STATUS SUMMARY ==========")

        print(con.execute("""
            SELECT
                PAYMENT_STATUS,
                COUNT(*) AS TRANSACTION_COUNT
            FROM transaction_payment_analysis
            GROUP BY PAYMENT_STATUS
            ORDER BY PAYMENT_STATUS
        """).fetchdf().to_string(index=False))

        print("\n========== PAYMENT DELAY BY SOURCE TYPE ==========")

        print(con.execute("""
            SELECT *
            FROM analytics_payment_delays
            ORDER BY SOURCE_TYPE, PAYMENT_STATUS
        """).fetchdf().to_string(index=False))

        print("\n========== PAYMENT ANALYTICS TOTALS ==========")

        print(con.execute("""
            SELECT
                COUNT(*) AS TOTAL_ROWS,
                COUNT(DISTINCT ROW_REF) AS UNIQUE_REFERENCES
            FROM transaction_payment_analysis
        """).fetchdf().to_string(index=False))

        print("\nPAYMENT ANALYTICS BUILD COMPLETE")

    finally:
        con.close()


if __name__ == "__main__":
    main()
