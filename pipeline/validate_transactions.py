from pathlib import Path
import re
import yaml
import duckdb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data" / "clean" / "harvestiq.duckdb"
RULES_PATH = PROJECT_ROOT / "config" / "transaction_validation_rules.yml"
REPORT_DIR = PROJECT_ROOT / "reports" / "quality"

DATE_FORMATS = [
    "%d-%m-%Y",
    "%Y-%m-%d",
    "%d/%m/%y",
    "%d/%m/%Y",
    "%d-%b-%y",
]


def is_blank(series):
    return series.fillna("").astype(str).str.strip().eq("")


def parse_dates(series):
    values = series.fillna("").astype(str).str.strip()
    result = pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns]")

    for fmt in DATE_FORMATS:
        parsed = pd.to_datetime(
            values.where(result.isna() & values.ne("")),
            format=fmt,
            errors="coerce"
        )
        result = result.fillna(parsed)

    return result


def validate_column(df, rule):
    name = rule["name"]
    values = df[name].fillna("").astype(str).str.strip()
    blank = values.eq("")
    failures = {}

    for check in rule["checks"]:
        invalid = pd.Series(False, index=df.index)

        if check == "not_empty":
            invalid = blank

        elif check == "no_whitespace_if_present":
            invalid = values.ne("") & values.str.fullmatch(r"\s*")

        elif check == "numeric":
            numeric = pd.to_numeric(
                values.str.replace(",", "", regex=False),
                errors="coerce"
            )
            invalid = values.ne("") & numeric.isna()

        elif check == "greater_than_zero":
            numeric = pd.to_numeric(
                values.str.replace(",", "", regex=False),
                errors="coerce"
            )
            invalid = numeric.notna() & numeric.le(0)

        elif check == "non_negative":
            numeric = pd.to_numeric(
                values.str.replace(",", "", regex=False),
                errors="coerce"
            )
            invalid = numeric.notna() & numeric.lt(0)

        elif check in ("valid_date", "valid_date_if_present"):
            parsed = parse_dates(values)
            invalid = values.ne("") & parsed.isna()

        elif check == "valid_mobile_characters_if_present":
            invalid = values.ne("") & ~values.str.fullmatch(r"[+\d\s().-]+")

        else:
            raise ValueError(f"Unknown validation rule: {check}")

        failures[check] = invalid

    all_invalid = pd.Series(False, index=df.index)

    for invalid in failures.values():
        all_invalid |= invalid

    return {
        "COLUMN": name,
        "TOTAL_ROWS": len(df),
        "VALID_ROWS": int((~all_invalid).sum()),
        "INVALID_ROWS": int(all_invalid.sum()),
        "MISSING_ROWS": int(blank.sum()),
        "STATUS": "PASS" if not all_invalid.any() else "FAIL",
        "FAILED_CHECKS": "; ".join(
            f"{check}: {int(mask.sum())}"
            for check, mask in failures.items()
            if mask.any()
        ),
    }, all_invalid


def identify_exceptions(df):
    """
    Create privacy-safe exception records.
    Personal and free-text source fields are inspected in memory only.
    """

    source_columns = [
        column for column in df.columns
        if column not in ("SOURCE_FILE", "SOURCE_MONTH", "SOURCE_ROW_NUMBER")
    ]

    exact_mask = df.duplicated(
        subset=source_columns,
        keep=False
    )

    unique_rows = df.drop_duplicates(subset=source_columns)

    conflicting_ids = set(
        unique_rows.groupby("TXN_NO", dropna=False)
        .size()
        .loc[lambda counts: counts > 1]
        .index
    )

    txn_counts = df.groupby("TXN_NO", dropna=False).size()
    repeated_ids = set(txn_counts[txn_counts > 1].index)

    reason_text = {
        "EXACT_DUPLICATE_ROW":
            "All original transaction fields match another row.",
        "CONFLICTING_TRANSACTION_ID":
            "Transaction ID is associated with multiple distinct source rows.",
        "DUPLICATE_TRANSACTION_ID_REVIEW":
            "Transaction ID is repeated and requires review.",
        "POSSIBLE_TEST_OR_DEMO_RECORD":
            "A test/demo indicator was detected in a private source field."
    }

    exceptions = []

    for position, (_, row) in enumerate(df.iterrows(), start=1):
        reasons = []

        if exact_mask.iloc[position - 1]:
            reasons.append("EXACT_DUPLICATE_ROW")

        txn_id = row["TXN_NO"]

        if txn_id in conflicting_ids:
            reasons.append("CONFLICTING_TRANSACTION_ID")
        elif txn_id in repeated_ids and not exact_mask.iloc[position - 1]:
            reasons.append("DUPLICATE_TRANSACTION_ID_REVIEW")

        # Inspect private fields without exporting their contents.
        name = str(row.get("PARTY_NAME", "")).strip().lower()
        remarks = str(row.get("REMARKS", "")).strip().lower()

        if re.search(r"\b(test|demo)\b", name + " " + remarks):
            reasons.append("POSSIBLE_TEST_OR_DEMO_RECORD")

        if reasons:
            exceptions.append({
                "ROW_REF": f"{row["SOURCE_FILE"]}::{int(row["SOURCE_ROW_NUMBER"]):06d}",
                "TXN_NO": str(txn_id),
                "TXN_DATE": str(row["TXN_DATE"]),
                "SOURCE_FILE": str(row["SOURCE_FILE"]),
                "SOURCE_MONTH": str(row["SOURCE_MONTH"]),
                "EXCEPTION_TYPE": "; ".join(reasons),
                "REASON": "; ".join(
                    reason_text[reason] for reason in reasons
                )
            })

    return pd.DataFrame(
        exceptions,
        columns=[
            "ROW_REF",
            "TXN_NO",
            "TXN_DATE",
            "SOURCE_FILE",
            "SOURCE_MONTH",
            "EXCEPTION_TYPE",
            "REASON"
        ]
    )


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(DB_PATH)

    if not RULES_PATH.exists():
        raise FileNotFoundError(RULES_PATH)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with RULES_PATH.open() as file:
        config = yaml.safe_load(file)

    rules = config["columns"]

    con = duckdb.connect(str(DB_PATH), read_only=True)

    try:
        df = con.execute(
            """
            SELECT * FROM transactions_raw
            ORDER BY SOURCE_FILE, SOURCE_ROW_NUMBER
            """
        ).df()
    finally:
        con.close()

    required_columns = {rule["name"] for rule in rules} | {
        "SOURCE_FILE", "SOURCE_MONTH", "SOURCE_ROW_NUMBER"
    }
    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Columns missing from transactions_raw: {sorted(missing_columns)}"
        )

    print("\n========== TRANSACTION COLUMN VALIDATION ==========")

    column_results = []
    row_invalid = pd.Series(False, index=df.index)

    for rule in rules:
        result, invalid = validate_column(df, rule)
        column_results.append(result)
        row_invalid |= invalid

        print(
            f"{result['COLUMN']:<15} "
            f"{result['STATUS']:<5} "
            f"Invalid: {result['INVALID_ROWS']:<5} "
            f"Missing: {result['MISSING_ROWS']:<5} "
            f"{result['FAILED_CHECKS']}"
        )

    validation_df = pd.DataFrame(column_results)
    validation_df.to_csv(
        REPORT_DIR / "transaction_column_validation.csv",
        index=False
    )

    exceptions_df = identify_exceptions(df)
    exceptions_df.to_csv(
        REPORT_DIR / "transaction_exceptions.csv",
        index=False
    )

    processing = pd.DataFrame({
        "ROW_REF": [
            f"{row.SOURCE_FILE}::{int(row.SOURCE_ROW_NUMBER):06d}"
            for row in df.itertuples(index=False)
        ],
        "TXN_NO": df["TXN_NO"].astype(str).tolist(),
        "TXN_DATE": df["TXN_DATE"].astype(str).tolist(),
        "SOURCE_FILE": df["SOURCE_FILE"].astype(str).tolist(),
        "SOURCE_MONTH": df["SOURCE_MONTH"].astype(str).tolist(),
        "COLUMN_VALIDATION_STATUS": [
            "FAIL" if invalid else "PASS"
            for invalid in row_invalid
        ]
    })

    exception_refs = set(exceptions_df["ROW_REF"])

    processing["EXCEPTION_STATUS"] = processing["ROW_REF"].apply(
        lambda value: (
            "REVIEW_REQUIRED"
            if value in exception_refs
            else "NO_EXCEPTION"
        )
    )

    processing["PROCESSING_STATUS"] = processing.apply(
        lambda row: (
            "REVIEW_REQUIRED"
            if row["COLUMN_VALIDATION_STATUS"] == "FAIL"
            or row["EXCEPTION_STATUS"] == "REVIEW_REQUIRED"
            else "VALIDATED"
        ),
        axis=1
    )

    processing.to_csv(
        REPORT_DIR / "transaction_processing_status.csv",
        index=False
    )

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Total transactions: {len(df):,}")
    print(f"Columns checked: {len(validation_df)}")
    print(f"Columns passed: {(validation_df['STATUS'] == 'PASS').sum()}")
    print(f"Columns failed: {(validation_df['STATUS'] == 'FAIL').sum()}")
    print(f"Rows with column validation failures: {row_invalid.sum()}")
    print(f"Exception rows: {len(exceptions_df)}")
    print(
        "Transactions requiring review: "
        f"{(processing['PROCESSING_STATUS'] == 'REVIEW_REQUIRED').sum()}"
    )

    print("\nReports generated:")
    print(REPORT_DIR / "transaction_column_validation.csv")
    print(REPORT_DIR / "transaction_exceptions.csv")
    print(REPORT_DIR / "transaction_processing_status.csv")

    print("\nRaw transactions table was not modified.")


if __name__ == "__main__":
    main()
