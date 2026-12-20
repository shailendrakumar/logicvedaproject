import duckdb
import pytest

from pipeline import ingest


@pytest.fixture
def sample_parquet(tmp_path):
    parquet_file = tmp_path / "sample.parquet"

    con = duckdb.connect(":memory:")

    con.execute("""
        CREATE TABLE sample AS
        SELECT
            1 AS VendorID,
            TIMESTAMP '2026-01-01 10:00:00' AS tpep_pickup_datetime,
            TIMESTAMP '2026-01-01 10:20:00' AS tpep_dropoff_datetime,
            1 AS passenger_count,
            2.5 AS trip_distance,
            10.0 AS total_amount

        UNION ALL

        SELECT
            1,
            TIMESTAMP '2026-01-01 11:00:00',
            TIMESTAMP '2026-01-01 11:20:00',
            1,
            -2.0,
            10.0

        UNION ALL

        SELECT
            1,
            TIMESTAMP '2026-01-01 12:00:00',
            TIMESTAMP '2026-01-01 11:50:00',
            1,
            3.0,
            15.0
    """)

    con.execute(
        "COPY sample TO ? (FORMAT PARQUET)",
        [str(parquet_file)]
    )

    con.close()

    return parquet_file


def test_ingestion_reconciles_records(sample_parquet, tmp_path, monkeypatch):
    db_file = tmp_path / "clean" / "test.duckdb"
    db_file.parent.mkdir(parents=True)

    monkeypatch.setattr(ingest, "RAW_FILE", sample_parquet)
    monkeypatch.setattr(ingest, "DB_FILE", db_file)

    ingest.ingest_data()

    con = duckdb.connect(str(db_file), read_only=True)

    input_count = con.execute(
        "SELECT COUNT(*) FROM ingestion_audit"
    ).fetchone()[0]

    audit = con.execute("""
        SELECT input_rows, loaded_rows, quarantined_rows,
               reconciliation_passed
        FROM ingestion_audit
    """).fetchone()

    clean_count = con.execute(
        "SELECT COUNT(*) FROM trips_clean"
    ).fetchone()[0]

    quarantine_count = con.execute(
        "SELECT COUNT(*) FROM trips_quarantine"
    ).fetchone()[0]

    con.close()

    assert input_count == 1
    assert audit == (3, 1, 2, True)
    assert clean_count == 1
    assert quarantine_count == 2


def test_ingestion_records_quality_issues(
    sample_parquet, tmp_path, monkeypatch
):
    db_file = tmp_path / "clean" / "test.duckdb"
    db_file.parent.mkdir(parents=True)

    monkeypatch.setattr(ingest, "RAW_FILE", sample_parquet)
    monkeypatch.setattr(ingest, "DB_FILE", db_file)

    ingest.ingest_data()

    con = duckdb.connect(str(db_file), read_only=True)

    issues = {
        row[0]
        for row in con.execute(
            "SELECT quality_issue FROM trips_quarantine"
        ).fetchall()
    }

    con.close()

    assert issues == {
        "negative_trip_distance",
        "invalid_trip_datetime"
    }


def test_ingestion_missing_file(tmp_path, monkeypatch):
    missing_file = tmp_path / "missing.parquet"

    monkeypatch.setattr(ingest, "RAW_FILE", missing_file)

    with pytest.raises(FileNotFoundError):
        ingest.ingest_data()
