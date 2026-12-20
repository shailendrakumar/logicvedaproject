from pathlib import Path
import duckdb

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_FILE = PROJECT_ROOT / "data/clean/harvestiq.duckdb"

REQUIRED_COLUMNS = {
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "trip_distance",
    "total_amount",
}


def validate_warehouse(db_file=DB_FILE):
    if not Path(db_file).exists():
        raise FileNotFoundError(f"Database not found: {db_file}")

    con = duckdb.connect(str(db_file), read_only=True)

    try:
        tables = {
            row[0]
            for row in con.execute("SHOW TABLES").fetchall()
        }

        required_tables = {
            "trips_clean",
            "trips_quarantine",
            "ingestion_audit",
        }

        missing_tables = required_tables - tables

        if missing_tables:
            raise ValueError(f"Missing tables: {missing_tables}")

        columns = {
            row[0]
            for row in con.execute(
                "DESCRIBE trips_clean"
            ).fetchall()
        }

        missing_columns = REQUIRED_COLUMNS - columns

        if missing_columns:
            raise ValueError(f"Missing columns: {missing_columns}")

        invalid_dates = con.execute("""
            SELECT COUNT(*)
            FROM trips_clean
            WHERE tpep_pickup_datetime IS NULL
               OR tpep_dropoff_datetime IS NULL
               OR tpep_dropoff_datetime < tpep_pickup_datetime
        """).fetchone()[0]

        negative_distances = con.execute("""
            SELECT COUNT(*)
            FROM trips_clean
            WHERE trip_distance < 0
        """).fetchone()[0]

        reconciliation_failed = con.execute("""
            SELECT COUNT(*)
            FROM ingestion_audit
            WHERE reconciliation_passed = FALSE
        """).fetchone()[0]

        if invalid_dates:
            raise ValueError(f"Invalid trip dates: {invalid_dates}")

        if negative_distances:
            raise ValueError(
                f"Negative trip distances: {negative_distances}"
            )

        if reconciliation_failed:
            raise ValueError("Ingestion reconciliation failed")

        print("Warehouse validation: PASSED")
        print(f"Required tables: {len(required_tables)}")
        print(f"Invalid dates: {invalid_dates}")
        print(f"Negative distances: {negative_distances}")

        return True

    finally:
        con.close()


if __name__ == "__main__":
    validate_warehouse()
