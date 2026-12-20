
from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = PROJECT_ROOT / "data/raw/tripdata.parquet"
DB_FILE = PROJECT_ROOT / "data/clean/harvestiq.duckdb"


def ingest_data():
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {RAW_FILE}")

    con = duckdb.connect(str(DB_FILE))

    try:
        print("\n========== HARVESTIQ INGESTION ==========")

        # 1. Read source data into staging
        con.execute("""
            CREATE OR REPLACE TEMP TABLE staged_trips AS
            SELECT
                *,
                CASE
                    WHEN tpep_pickup_datetime IS NULL
                        THEN 'missing_pickup_datetime'
                    WHEN tpep_dropoff_datetime IS NULL
                        THEN 'missing_dropoff_datetime'
                    WHEN tpep_dropoff_datetime < tpep_pickup_datetime
                        THEN 'invalid_trip_datetime'
                    WHEN trip_distance < 0
                        THEN 'negative_trip_distance'
                    WHEN total_amount IS NULL
                        THEN 'missing_total_amount'
                    ELSE NULL
                END AS quality_issue
            FROM read_parquet(?)
        """, [str(RAW_FILE)])

        # 2. Count source records
        input_count = con.execute("""
            SELECT COUNT(*) FROM staged_trips
        """).fetchone()[0]

        # 3. Save accepted records
        con.execute("""
            CREATE OR REPLACE TABLE trips_clean AS
            SELECT * EXCLUDE (quality_issue)
            FROM staged_trips
            WHERE quality_issue IS NULL
        """)

        # 4. Save rejected records with reasons
        con.execute("""
            CREATE OR REPLACE TABLE trips_quarantine AS
            SELECT *
            FROM staged_trips
            WHERE quality_issue IS NOT NULL
        """)

        # 5. Calculate counts
        clean_count = con.execute("""
            SELECT COUNT(*) FROM trips_clean
        """).fetchone()[0]

        quarantine_count = con.execute("""
            SELECT COUNT(*) FROM trips_quarantine
        """).fetchone()[0]

        # 6. Create ingestion audit
        con.execute("""
            CREATE OR REPLACE TABLE ingestion_audit AS
            SELECT
                CURRENT_TIMESTAMP AS ingestion_time,
                ? AS source_file,
                ? AS input_rows,
                ? AS loaded_rows,
                ? AS quarantined_rows,
                ? = (? + ?) AS reconciliation_passed
        """, [
            RAW_FILE.name,
            input_count,
            clean_count,
            quarantine_count,
            input_count,
            clean_count,
            quarantine_count
        ])

        # 7. Print results
        print(f"Input records:       {input_count:,}")
        print(f"Clean records:       {clean_count:,}")
        print(f"Quarantined records: {quarantine_count:,}")

        reconciliation = clean_count + quarantine_count

        print(f"Reconciled records:  {reconciliation:,}")

        assert input_count == reconciliation, (
            "Row reconciliation failed!"
        )

        print("\nSUCCESS: Ingestion completed!")
        print("Row reconciliation: PASSED")

    finally:
        con.close()


if __name__ == "__main__":
    ingest_data()
