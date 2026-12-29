import duckdb

DB_PATH = "data/clean/harvestiq.duckdb"


def main():
    con = duckdb.connect(DB_PATH)

    try:
        con.execute("""
            CREATE OR REPLACE TABLE analytics_payment_performance AS
            SELECT
                SOURCE_TYPE,

                COUNT(*) AS TOTAL_TRANSACTIONS,

                COUNT(*) FILTER (
                    WHERE PAYMENT_STATUS = 'ON_TIME'
                ) AS ON_TIME_COUNT,

                COUNT(*) FILTER (
                    WHERE PAYMENT_STATUS = 'LATE'
                ) AS LATE_COUNT,

                COUNT(*) FILTER (
                    WHERE PAYMENT_STATUS = 'MISSING_PAYMENT_DATE'
                ) AS MISSING_DATE_COUNT,

                COUNT(*) FILTER (
                    WHERE PAYMENT_STATUS = 'PAYMENT_BEFORE_TRANSACTION'
                ) AS DATE_ANOMALY_COUNT,

                COUNT(*) FILTER (
                    WHERE PAYMENT_STATUS IN ('ON_TIME', 'LATE')
                ) AS VALID_PAYMENT_COUNT,

                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE PAYMENT_STATUS = 'ON_TIME'
                    )
                    / NULLIF(
                        COUNT(*) FILTER (
                            WHERE PAYMENT_STATUS IN ('ON_TIME', 'LATE')
                        ), 0
                    ),
                    2
                ) AS ON_TIME_PERCENTAGE

            FROM transaction_payment_analysis
            GROUP BY SOURCE_TYPE
        """)

        print("\n========== PAYMENT PERFORMANCE ==========")

        print(con.execute("""
            SELECT *
            FROM analytics_payment_performance
            ORDER BY SOURCE_TYPE
        """).fetchdf().to_string(index=False))

        print("\n========== OVERALL PAYMENT PERFORMANCE ==========")

        print(con.execute("""
            SELECT
                SUM(TOTAL_TRANSACTIONS) AS TOTAL_TRANSACTIONS,
                SUM(ON_TIME_COUNT) AS ON_TIME_COUNT,
                SUM(LATE_COUNT) AS LATE_COUNT,
                SUM(MISSING_DATE_COUNT) AS MISSING_DATE_COUNT,
                SUM(DATE_ANOMALY_COUNT) AS DATE_ANOMALY_COUNT,
                SUM(VALID_PAYMENT_COUNT) AS VALID_PAYMENT_COUNT,
                ROUND(
                    100.0 * SUM(ON_TIME_COUNT)
                    / NULLIF(SUM(VALID_PAYMENT_COUNT), 0),
                    2
                ) AS ON_TIME_PERCENTAGE
            FROM analytics_payment_performance
        """).fetchdf().to_string(index=False))

        print("\nPAYMENT PERFORMANCE BUILD COMPLETE")

    finally:
        con.close()


if __name__ == "__main__":
    main()
