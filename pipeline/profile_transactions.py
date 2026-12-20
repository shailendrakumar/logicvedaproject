
from pathlib import Path
import re

import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_FILE = PROJECT_ROOT / "data" / "clean" / "harvestiq.duckdb"

COLUMNS = [
    "TXN_NO", "TXN_DATE", "TYPE", "PARTY_CODE", "PARTY_NAME",
    "MOBILE", "VILLAGE", "VARIETY", "GRADE", "QTY", "UNIT",
    "RATE", "AMOUNT", "MARKET", "PAY_DATE", "REMARKS", "CHAWL_NO",
]


def classify_date(value):
    value = str(value).strip()

    if not value:
        return "BLANK"

    patterns = {
        "DD-MM-YYYY": r"^\d{2}-\d{2}-\d{4}$",
        "YYYY-MM-DD": r"^\d{4}-\d{2}-\d{2}$",
        "DD/MM/YY": r"^\d{2}/\d{2}/\d{2}$",
        "DD/MM/YYYY": r"^\d{2}/\d{2}/\d{4}$",
        "D-MMM-YY": r"^\d{1,2}-[A-Za-z]{3}-\d{2}$",
        "OTHER": r".*",
    }

    for label, pattern in patterns.items():
        if re.fullmatch(pattern, value, flags=re.IGNORECASE):
            return label

    return "OTHER"


def profile_transactions():
    if not DB_FILE.exists():
        raise FileNotFoundError(DB_FILE)

    con = duckdb.connect(str(DB_FILE), read_only=True)

    try:
        df = con.execute(
            "SELECT * FROM transactions_raw"
        ).df()

        print("\n========== HARVESTIQ TRANSACTION PROFILING ==========")
        print(f"Total records: {len(df):,}")
        print(f"Total columns: {len(df.columns)}")

        # 1. Missing values
        print("\n========== 1. MISSING VALUE ANALYSIS ==========")

        missing = []

        for column in COLUMNS:
            count = (
                df[column]
                .fillna("")
                .astype(str)
                .str.strip()
                .eq("")
                .sum()
            )

            missing.append({
                "column": column,
                "missing_count": int(count),
                "missing_percentage": round(
                    count / len(df) * 100, 2
                ),
            })

        print(
            pd.DataFrame(missing).to_string(index=False)
        )

        # 2. Transaction types
        print("\n========== 2. TRANSACTION TYPES ==========")

        print(
            df["TYPE"]
            .fillna("")
            .str.strip()
            .str.upper()
            .value_counts(dropna=False)
            .to_string()
        )

        # 3. Units
        print("\n========== 3. UNIT DISTRIBUTION ==========")

        print(
            df["UNIT"]
            .fillna("")
            .str.strip()
            .str.upper()
            .value_counts(dropna=False)
            .to_string()
        )

        # 4. Grades
        print("\n========== 4. GRADE DISTRIBUTION ==========")

        print(
            df["GRADE"]
            .fillna("")
            .str.strip()
            .str.upper()
            .value_counts(dropna=False)
            .to_string()
        )

        # 5. Markets
        print("\n========== 5. MARKET DISTRIBUTION ==========")

        print(
            df["MARKET"]
            .fillna("")
            .str.strip()
            .value_counts(dropna=False)
            .head(30)
            .to_string()
        )

        # 6. Date format analysis
        print("\n========== 6. TXN_DATE FORMAT ANALYSIS ==========")

        for column in ["TXN_DATE", "PAY_DATE"]:
            print(f"\n{column}:")

            formats = df[column].apply(classify_date)

            print(formats.value_counts().to_string())

            print("\nSample original values:")
            print(
                df.loc[
                    df[column].fillna("").str.strip().ne(""),
                    column
                ]
                .drop_duplicates()
                .head(15)
                .to_string(index=False)
            )

        # 7. Numeric field validation
        print("\n========== 7. NUMERIC FIELD ANALYSIS ==========")

        for column in ["QTY", "RATE", "AMOUNT"]:
            original = df[column].fillna("").astype(str).str.strip()

            cleaned = original.str.replace(",", "", regex=False)

            numeric = pd.to_numeric(
                cleaned.replace("", pd.NA),
                errors="coerce"
            )

            invalid = original.ne("") & numeric.isna()

            print(f"\n{column}")
            print(f"Valid numeric values: {numeric.notna().sum():,}")
            print(f"Blank values: {original.eq('').sum():,}")
            print(f"Invalid nonblank values: {invalid.sum():,}")

            if invalid.any():
                print("Invalid examples:")
                print(
                    original[invalid]
                    .drop_duplicates()
                    .head(10)
                    .to_string(index=False)
                )

        # 8. Duplicate transaction numbers
        print("\n========== 8. DUPLICATE TXN_NO ANALYSIS ==========")

        txn_numbers = df["TXN_NO"].fillna("").astype(str).str.strip()

        blank_txn = txn_numbers.eq("").sum()

        nonblank_txn = txn_numbers[txn_numbers.ne("")]

        duplicate_rows = nonblank_txn.duplicated(keep=False).sum()
        duplicate_values = (
            nonblank_txn[
                nonblank_txn.duplicated(keep=False)
            ]
            .nunique()
        )

        print(f"Blank transaction numbers: {blank_txn:,}")
        print(f"Rows with duplicate transaction numbers: {duplicate_rows:,}")
        print(f"Distinct duplicated transaction numbers: {duplicate_values:,}")

        if duplicate_values:
            print("\nDuplicate transaction number examples:")

            print(
                nonblank_txn[
                    nonblank_txn.duplicated(keep=False)
                ]
                .value_counts()
                .head(15)
                .to_string()
            )

        # 9. Monthly record distribution
        print("\n========== 9. MONTHLY RECORD DISTRIBUTION ==========")

        print(
            df["SOURCE_MONTH"]
            .value_counts()
            .sort_index()
            .to_string()
        )

        print("\n========== PROFILING COMPLETED ==========")
        print("No source data or database tables were modified.")

    finally:
        con.close()


if __name__ == "__main__":
    profile_transactions()
