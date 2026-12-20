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
    exceptions = []

    # Exact duplicate rows: compare original 17 transaction fields.
    source_columns = [
        column for column in df.columns
        if column not in ("SOURCE_FILE", "SOURCE_MONTH")
    ]

    exact_mask = df.duplicated(
        subset=source_columns,
        keep=False
    )

    # Conflicting transaction IDs: same ID, different source values.
    txn_counts = df.groupby("TXN_NO", dropna=False).size()
    duplicate_ids = set(txn_counts[txn_counts > 1].index)

    for index, row in df.iterrows():
        reasons = []

        if exact_mask.loc[index]:
            reasons.append("EXACT_DUPLICATE_ROW")

        if row["TXN_NO"] in duplicate_ids:
            reasons.append("DUPLICATE_TRANSACTION_ID")

        name = str(row["PARTY_NAME"]).strip().lower()
        remarks = str(row["REMARKS"]).strip().lower()

        if re.search(r"\b(test|demo)\b", name + " " + remarks):
            reasons.append("POSSIBLE_TEST_OR_DEMO_RECORD")

        if reasons:
            record = row.to_dict()
            record["EXCEPTION_TYPE"] = "; ".join(reasons)
            record["REASON"] = "; ".join(
                {
                    "EXACT_DUPLICATE_ROW": "All original transaction fields match another row.",
                    "DUPLICATE_TRANSACTION_ID": "Transaction ID occurs more than once; review for conflict.",
                    "POSSIBLE_TEST_OR_DEMO_RECORD": "Party name or remarks contains test/demo keyword."
                }[reason]
                for reason in reasons
            )
            exceptions.append(record)

    return pd.DataFrame(exceptions)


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
            "SELECT * FROM transactions_raw"
        ).df()
    finally:
        con.close()

    required_columns = {rule["name"] for rule in rules}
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

    processing = df[["TXN_NO", "TXN_DATE", "SOURCE_FILE", "SOURCE_MONTH"]].copy()
    processing["COLUMN_VALIDATION_STATUS"] = [
        "FAIL" if invalid else "PASS"
        for invalid in row_invalid
    ]

    exception_ids = set(
        exceptions_df["TXN_NO"].astype(str)
    ) if not exceptions_df.empty else set()

    processing["EXCEPTION_STATUS"] = processing["TXN_NO"].astype(str).apply(
        lambda value: "REVIEW_REQUIRED"
        if value in exception_ids else "NO_EXCEPTION"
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
