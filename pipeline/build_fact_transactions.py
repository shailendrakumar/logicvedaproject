import duckdb

DB_PATH = "data/clean/harvestiq.duckdb"


def main():
    con = duckdb.connect(DB_PATH)

    try:
        print("\n========== BUILDING FACT TRANSACTIONS ==========")

        con.execute("""
            CREATE OR REPLACE TABLE fact_transactions AS
            SELECT
                f.ROW_REF,
                f.TXN_NO,
                c.DATE_KEY,
                m.MARKET_ID,
                v.VARIETY_ID,
                g.GRADE_ID,
                t.TRANSACTION_TYPE_ID,

                f.SOURCE_TYPE,
                f.TRANSACTION_CATEGORY,
                f.FARMER_ID,
                f.IDENTITY_STATUS,

                f.QTY_QTL,
                f.UNIT,
                f.RATE_QTL,
                f.SOURCE_AMOUNT,
                f.CALCULATED_AMOUNT,
                f.AMOUNT_MISMATCH,

                f.PAY_DATE,
                f.SOURCE_FILE,
                f.SOURCE_MONTH,
                f.PROCESSING_STATUS

            FROM transactions_clean f

            LEFT JOIN dim_calendar c
                ON f.TXN_DATE = c.DATE_KEY

            LEFT JOIN dim_market m
                ON TRIM(f.MARKET) = m.SOURCE_MARKET

            LEFT JOIN dim_variety v
                ON TRIM(f.VARIETY) = v.SOURCE_VARIETY

            LEFT JOIN dim_grade g
                ON TRIM(f.GRADE) = g.SOURCE_GRADE

            LEFT JOIN dim_transaction_type t
                ON TRIM(f.TRANSACTION_TYPE)
                   = t.SOURCE_TRANSACTION_TYPE
        """)

        result = con.execute("""
            SELECT
                COUNT(*) AS TOTAL_ROWS,
                COUNT(DISTINCT ROW_REF) AS UNIQUE_ROW_REFS,
                COUNT(*) FILTER (WHERE DATE_KEY IS NULL)
                    AS MISSING_DATE_KEYS,
                COUNT(*) FILTER (WHERE MARKET_ID IS NULL)
                    AS MISSING_MARKET_KEYS,
                COUNT(*) FILTER (WHERE VARIETY_ID IS NULL)
                    AS MISSING_VARIETY_KEYS,
                COUNT(*) FILTER (WHERE GRADE_ID IS NULL)
                    AS MISSING_GRADE_KEYS,
                COUNT(*) FILTER (WHERE TRANSACTION_TYPE_ID IS NULL)
                    AS MISSING_TYPE_KEYS
            FROM fact_transactions
        """).fetchdf()

        print(result.to_string(index=False))

        print("\n========== FACT TABLE CREATED ==========")

    finally:
        con.close()


if __name__ == "__main__":
    main()
