import duckdb
import pytest

from pipeline.validate import validate_warehouse


def create_warehouse(db_file, invalid_date=False, negative_distance=False):
    con = duckdb.connect(str(db_file))

    dropoff = (
        "TIMESTAMP '2026-01-01 09:00:00'"
        if invalid_date
        else "TIMESTAMP '2026-01-01 10:30:00'"
    )

    distance = -2.0 if negative_distance else 3.5

    con.execute(f"""
        CREATE TABLE trips_clean AS
        SELECT
            1 AS VendorID,
            TIMESTAMP '2026-01-01 10:00:00' AS tpep_pickup_datetime,
            {dropoff} AS tpep_dropoff_datetime,
            {distance} AS trip_distance,
            20.0 AS total_amount
    """)

    con.execute("""
        CREATE TABLE trips_quarantine (
            quality_issue VARCHAR
        )
    """)

    con.execute("""
        CREATE TABLE ingestion_audit AS
        SELECT TRUE AS reconciliation_passed
    """)

    con.close()


def test_valid_warehouse_passes(tmp_path):
    db_file = tmp_path / "valid.duckdb"
    create_warehouse(db_file)

    assert validate_warehouse(db_file) is True


def test_invalid_dates_fail(tmp_path):
    db_file = tmp_path / "invalid_dates.duckdb"
    create_warehouse(db_file, invalid_date=True)

    with pytest.raises(ValueError, match="Invalid trip dates"):
        validate_warehouse(db_file)


def test_negative_distance_fails(tmp_path):
    db_file = tmp_path / "negative_distance.duckdb"
    create_warehouse(db_file, negative_distance=True)

    with pytest.raises(ValueError, match="Negative trip distances"):
        validate_warehouse(db_file)


def test_missing_database_fails(tmp_path):
    db_file = tmp_path / "missing.duckdb"

    with pytest.raises(FileNotFoundError):
        validate_warehouse(db_file)
