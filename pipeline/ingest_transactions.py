
from pathlib import Path
import hashlib
import subprocess

import duckdb
import pandas as pd


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FOLDER = PROJECT_ROOT / "data" / "raw" / "transactions"
DB_PATH = PROJECT_ROOT / "data" / "clean" / "harvestiq.duckdb"

LOG_FOLDER = PROJECT_ROOT / "reports" / "quality"
LOG_CSV = LOG_FOLDER / "transaction_load_log.csv"

EXPECTED_FILES = 12

# All original transaction fields are preserved as strings.
# No automatic cleaning or standardization is performed.


# --------------------------------------------------
# CHECKSUM
# --------------------------------------------------

def calculate_sha256(file_path: Path) -> str:
    """Calculate SHA-256 checksum without modifying the file."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# --------------------------------------------------
# MAIN INGESTION
# --------------------------------------------------

def main():

    LOG_FOLDER.mkdir(parents=True, exist_ok=True)

    files = sorted(RAW_FOLDER.glob("GVFPC_txn_*.csv"))

    if len(files) != EXPECTED_FILES:
        raise ValueError(
            f"Expected {EXPECTED_FILES} monthly files, "
            f"but found {len(files)} in {RAW_FOLDER}"
        )

    print("\n========== TRANSACTION INGESTION ==========")
    print(f"Source folder: {RAW_FOLDER}")
    print(f"Files found: {len(files)}")

    all_data = []
    log_records = []

    # --------------------------------------------------
    # READ AND COUNT EACH ORIGINAL FILE
    # --------------------------------------------------

    for file_path in files:

        print(f"\nProcessing: {file_path.name}")

        # Checksum before reading/loading
        checksum_before = calculate_sha256(file_path)

        # Preserve all original values as strings
        df = pd.read_csv(
            file_path,
            dtype="string",
            keep_default_na=False
        )

        source_rows = len(df)

        df["SOURCE_ROW_NUMBER"] = range(1, source_rows + 1)

        # Extract month from filename
        source_month = file_path.stem.replace(
            "GVFPC_txn_", ""
        )

        # Preserve source information
        df["SOURCE_FILE"] = file_path.name
        df["SOURCE_MONTH"] = source_month

        # All rows are loaded; none are set aside
        loaded_rows = source_rows
        set_aside_rows = 0

        difference = (
            source_rows - loaded_rows - set_aside_rows
        )

        all_data.append(df)

        log_records.append({
            "SOURCE_FILE": file_path.name,
            "SOURCE_MONTH": source_month,
            "SOURCE_ROWS": source_rows,
            "LOADED_ROWS": loaded_rows,
            "SET_ASIDE_ROWS": set_aside_rows,
            "RECONCILIATION_DIFFERENCE": difference,
            "SHA256_BEFORE": checksum_before
        })

        print(f"Source rows: {source_rows:,}")
        print(f"Loaded rows planned: {loaded_rows:,}")
        print(f"Set-aside rows: {set_aside_rows:,}")
        print(f"Reconciliation difference: {difference}")

    # --------------------------------------------------
    # COMBINE MONTHLY DATA
    # --------------------------------------------------

    transactions_df = pd.concat(
        all_data,
        ignore_index=True
    )

    expected_total = sum(
        record["SOURCE_ROWS"]
        for record in log_records
    )

    print("\n========== DATABASE LOAD ==========")
    print(f"Total source rows: {expected_total:,}")

    # --------------------------------------------------
    # LOAD INTO DUCKDB
    # --------------------------------------------------

    con = duckdb.connect(str(DB_PATH))

    try:

        con.register(
            "transactions_df",
            transactions_df
        )

        # Replace only the transaction raw table.
        # Existing NYC tables remain untouched.
        con.execute("""
            CREATE OR REPLACE TABLE transactions_raw AS
            SELECT * FROM transactions_df
        """)

        con.unregister("transactions_df")

        # Verify actual database row counts by month
        db_counts = con.execute("""
            SELECT
                SOURCE_MONTH,
                COUNT(*) AS LOADED_ROWS
            FROM transactions_raw
            GROUP BY SOURCE_MONTH
        """).df()

        db_count_map = dict(
            zip(
                db_counts["SOURCE_MONTH"],
                db_counts["LOADED_ROWS"]
            )
        )

        # --------------------------------------------------
        # POST-LOAD CHECKSUM AND RECONCILIATION
        # --------------------------------------------------

        for record in log_records:

            file_path = RAW_FOLDER / record["SOURCE_FILE"]

            checksum_after = calculate_sha256(file_path)

            actual_loaded = int(
                db_count_map.get(
                    record["SOURCE_MONTH"],
                    0
                )
            )

            record["LOADED_ROWS"] = actual_loaded
            record["RECONCILIATION_DIFFERENCE"] = (
                record["SOURCE_ROWS"]
                - actual_loaded
                - record["SET_ASIDE_ROWS"]
            )

            record["SHA256_AFTER"] = checksum_after

            record["CHECKSUM_MATCH"] = (
                record["SHA256_BEFORE"] == checksum_after
            )

        # --------------------------------------------------
        # SAVE LOAD LOG IN DUCKDB
        # --------------------------------------------------

        log_df = pd.DataFrame(log_records)

        con.register("load_log_df", log_df)

        con.execute("""
            CREATE OR REPLACE TABLE transaction_ingestion_audit AS
            SELECT * FROM load_log_df
        """)

        con.unregister("load_log_df")

        # Verify total raw records
        actual_total = con.execute("""
            SELECT COUNT(*) FROM transactions_raw
        """).fetchone()[0]

    finally:
        con.close()

    # --------------------------------------------------
    # SAVE LOAD LOG AS CSV
    # --------------------------------------------------

    log_df.to_csv(LOG_CSV, index=False)

    # --------------------------------------------------
    # FINAL VALIDATION
    # --------------------------------------------------

    reconciliation_passed = (
        (log_df["RECONCILIATION_DIFFERENCE"] == 0).all()
        and actual_total == expected_total
    )

    checksum_passed = log_df["CHECKSUM_MATCH"].all()

    print("\n========== MONTHLY LOAD LOG ==========")

    print(
        log_df[
            [
                "SOURCE_MONTH",
                "SOURCE_ROWS",
                "LOADED_ROWS",
                "SET_ASIDE_ROWS",
                "RECONCILIATION_DIFFERENCE",
                "CHECKSUM_MATCH"
            ]
        ].to_string(index=False)
    )

    print("\n========== FINAL RESULT ==========")
    print(f"Total source rows: {expected_total:,}")
    print(f"Total database rows: {actual_total:,}")
    print(f"Monthly reconciliation: {'PASSED' if reconciliation_passed else 'FAILED'}")
    print(f"Raw file checksum verification: {'PASSED' if checksum_passed else 'FAILED'}")
    print(f"Load log: {LOG_CSV}")

    if not reconciliation_passed:
        raise RuntimeError("Transaction row reconciliation FAILED.")

    if not checksum_passed:
        raise RuntimeError("One or more raw file checksums changed.")

    print("\nTRANSACTION INGESTION COMPLETED SUCCESSFULLY.")

    # Run transaction validation after successful ingestion.
    print("\nStarting automatic transaction validation...")

    subprocess.run(
        [
            __import__("sys").executable,
            "-m",
            "pipeline.validate_transactions"
        ],
        cwd=PROJECT_ROOT,
        check=True
    )



if __name__ == "__main__":
    main()
