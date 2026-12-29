from pathlib import Path
import re
import yaml
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data/clean/harvestiq.duckdb"
CONFIG_PATH = ROOT / "config/transaction_cleaning_rules.yml"
REPORT_DIR = ROOT / "reports/quality"

DATE_FORMATS = [
    "%d-%m-%Y",
    "%Y-%m-%d",
    "%d/%m/%y",
    "%d/%m/%Y",
    "%d-%b-%y",
]

CLEAN_COLUMNS = [
    "ROW_REF", "TXN_NO", "SOURCE_TYPE", "TXN_DATE",
    "TRANSACTION_TYPE", "TRANSACTION_CATEGORY",
    "FARMER_ID", "IDENTITY_STATUS", "VARIETY", "GRADE",
    "QTY_QTL", "UNIT", "RATE_QTL", "SOURCE_AMOUNT",
    "CALCULATED_AMOUNT", "AMOUNT_MISMATCH", "MARKET",
    "PAY_DATE", "SOURCE_FILE", "SOURCE_MONTH",
    "PROCESSING_STATUS"
]

SET_ASIDE_COLUMNS = [
    "ROW_REF", "TXN_NO", "TXN_DATE", "SOURCE_FILE",
    "SOURCE_MONTH", "EXCEPTION_TYPE", "REASON",
    "PROCESSING_STATUS"
]


def number(value):
    return pd.to_numeric(
        pd.Series([value]).astype(str).str.replace(",", "", regex=False),
        errors="coerce"
    ).iloc[0]


def parse_date(value):
    value = str(value).strip()

    if not value:
        return pd.NaT

    for fmt in DATE_FORMATS:
        result = pd.to_datetime(value, format=fmt, errors="coerce")
        if pd.notna(result):
            return result.date()

    return pd.NaT


def row_reference(row):
    return (
        f"{row['SOURCE_FILE']}::"
        f"{int(row['SOURCE_ROW_NUMBER']):06d}"
    )


def quantity_to_qtl(row, config):
    unit = str(row["UNIT"]).strip().upper()
    qty = number(row["QTY"])

    if pd.isna(qty) or qty <= 0:
        raise ValueError("INVALID_QUANTITY")

    rules = config["quantity"]["conversions"]

    if unit not in rules:
        raise ValueError("UNSUPPORTED_UNIT")

    multiplier = float(rules[unit]["multiplier"])
    divisor = float(rules[unit]["divisor"])

    if unit in ("BAGS", "GONYA"):
        default_weight = (
            config["quantity"]["default_bag_weight_kg"]
            if unit == "BAGS"
            else config["quantity"]["default_gonya_weight_kg"]
        )

        remarks = str(row.get("REMARKS", "")).strip().lower()

        # A stated alternative bag weight must be handled explicitly.
        if re.search(r"\b(?:bag|bags|gonya|goni)\b", remarks):
            match = re.search(
                r"(\d+(?:\.\d+)?)\s*kg",
                remarks
            )

            if match:
                weight = float(match.group(1))
                if weight <= 0:
                    raise ValueError("INVALID_REMARK_WEIGHT")
                multiplier = weight / 100.0
                divisor = 1.0
            elif re.search(r"\b(?:kg|kilo|kilogram)\b", remarks):
                raise ValueError("AMBIGUOUS_REMARK_WEIGHT")
            else:
                multiplier = default_weight / 100.0
                divisor = 1.0

    return float(qty * multiplier / divisor)


def normalize_rate(value, config):
    rate = number(value)

    if pd.isna(rate) or rate < 0:
        raise ValueError("INVALID_RATE")

    rules = config["rate"]

    if rate < float(rules["threshold"]):
        rate *= float(rules["below_threshold_multiplier"])
    else:
        rate *= float(rules["otherwise_multiplier"])

    return float(rate)


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with CONFIG_PATH.open() as file:
        config = yaml.safe_load(file)

    con = duckdb.connect(str(DB_PATH))

    try:
        raw = con.execute("""
            SELECT *
            FROM transactions_raw
            ORDER BY SOURCE_FILE, SOURCE_ROW_NUMBER
        """).fetchdf()

        processing = pd.read_csv(
            REPORT_DIR / "transaction_processing_status.csv",
            dtype=str
        )

        exceptions = pd.read_csv(
            REPORT_DIR / "transaction_exceptions.csv",
            dtype=str
        )

        if len(raw) != len(processing):
            raise ValueError("Processing report row count mismatch.")

        if raw["SOURCE_ROW_NUMBER"].isna().any():
            raise ValueError("Missing source row numbers.")

        raw["ROW_REF"] = raw.apply(row_reference, axis=1)

        if raw["ROW_REF"].duplicated().any():
            raise ValueError("Duplicate source row references.")

        if processing["ROW_REF"].duplicated().any():
            raise ValueError("Duplicate processing references.")

        processing_map = processing.set_index("ROW_REF").to_dict("index")
        exception_map = exceptions.set_index("ROW_REF").to_dict("index")

        clean_rows = []
        aside_rows = []

        for _, row in raw.iterrows():
            ref = row["ROW_REF"]
            status = processing_map.get(ref)

            if status is None:
                raise ValueError(f"Missing processing status: {ref}")

            exception = exception_map.get(ref)

            reason = None
            exception_type = None

            if status["PROCESSING_STATUS"] == "REVIEW_REQUIRED":
                reason = (
                    exception["REASON"]
                    if exception else "Column validation failure."
                )
                exception_type = (
                    exception["EXCEPTION_TYPE"]
                    if exception else "COLUMN_VALIDATION_FAILURE"
                )

            try:
                if reason is None:
                    txn_date = parse_date(row["TXN_DATE"])
                    if pd.isna(txn_date):
                        raise ValueError("INVALID_TRANSACTION_DATE")

                    pay_date = parse_date(row["PAY_DATE"])

                    qty_qtl = quantity_to_qtl(row, config)
                    rate_qtl = normalize_rate(row["RATE"], config)

                    source_amount = number(row["AMOUNT"])

                    if pd.isna(source_amount):
                        raise ValueError("INVALID_SOURCE_AMOUNT")

                    calculated_amount = qty_qtl * rate_qtl

                    amount_mismatch = abs(
                        float(source_amount) - calculated_amount
                    ) > 1.0

                    source_type = str(row["TYPE"]).strip().upper()

                    # Preserve original type; do not assert provisional mapping.
                    clean_rows.append({
                        "ROW_REF": ref,
                        "TXN_NO": str(row["TXN_NO"]),
                        "SOURCE_TYPE": source_type,
                        "TXN_DATE": txn_date,
                        "TRANSACTION_TYPE": source_type,
                        "TRANSACTION_CATEGORY": None,
                        "FARMER_ID": None,
                        "IDENTITY_STATUS": "UNRESOLVED",
                        "VARIETY": str(row["VARIETY"]).strip(),
                        "GRADE": str(row["GRADE"]).strip(),
                        "QTY_QTL": qty_qtl,
                        "UNIT": "QTL",
                        "RATE_QTL": rate_qtl,
                        "SOURCE_AMOUNT": float(source_amount),
                        "CALCULATED_AMOUNT": calculated_amount,
                        "AMOUNT_MISMATCH": bool(amount_mismatch),
                        "MARKET": (
                            str(row["MARKET"]).strip() or None
                        ),
                        "PAY_DATE": (
                            None if pd.isna(pay_date) else pay_date
                        ),
                        "SOURCE_FILE": row["SOURCE_FILE"],
                        "SOURCE_MONTH": row["SOURCE_MONTH"],
                        "PROCESSING_STATUS": (
                            "LOADED_WITH_CORRECTION"
                            if (
                                str(row["UNIT"]).strip().upper() != "QTL"
                                or number(row["RATE"]) < 100
                            )
                            else "LOADED"
                        )
                    })

            except ValueError as error:
                reason = str(error)
                exception_type = "CLEANING_RULE_EXCEPTION"

            if reason is not None:
                aside_rows.append({
                    "ROW_REF": ref,
                    "TXN_NO": str(row["TXN_NO"]),
                    "TXN_DATE": parse_date(row["TXN_DATE"]),
                    "SOURCE_FILE": row["SOURCE_FILE"],
                    "SOURCE_MONTH": row["SOURCE_MONTH"],
                    "EXCEPTION_TYPE": exception_type,
                    "REASON": reason,
                    "PROCESSING_STATUS": "SET_ASIDE"
                })

        clean = pd.DataFrame(clean_rows, columns=CLEAN_COLUMNS)
        set_aside = pd.DataFrame(aside_rows, columns=SET_ASIDE_COLUMNS)

        accounted = len(clean) + len(set_aside)

        if accounted != len(raw):
            raise ValueError(
                f"Reconciliation failed: {len(raw)} source, "
                f"{len(clean)} clean, {len(set_aside)} set aside."
            )

        all_refs = set(clean["ROW_REF"]) | set(set_aside["ROW_REF"])

        if len(all_refs) != len(raw):
            raise ValueError("Duplicate or missing output row references.")

        # Privacy guard: direct identity fields are never output.
        forbidden = {
            "PARTY_NAME", "MOBILE", "VILLAGE", "REMARKS",
            "PARTY_ADDRESS", "ADDRESS", "PARTY_CODE"
        }

        if forbidden.intersection(clean.columns):
            raise ValueError("Privacy schema check failed.")

        if forbidden.intersection(set_aside.columns):
            raise ValueError("Set-aside privacy schema check failed.")

        con.register("clean_df", clean)
        con.register("aside_df", set_aside)

        con.execute("""
            CREATE OR REPLACE TABLE transactions_clean AS
            SELECT * FROM clean_df
        """)

        con.execute("""
            CREATE OR REPLACE TABLE transactions_set_aside AS
            SELECT * FROM aside_df
        """)

        con.unregister("clean_df")
        con.unregister("aside_df")

        reconciliation = pd.DataFrame([{
            "SOURCE_ROWS": len(raw),
            "CLEAN_ROWS": len(clean),
            "SET_ASIDE_ROWS": len(set_aside),
            "ACCOUNTED_ROWS": accounted,
            "RECONCILIATION_DIFFERENCE": len(raw) - accounted,
            "UNIQUE_OUTPUT_REFERENCES": len(all_refs),
            "STATUS": "PASS"
        }])

        reconciliation.to_csv(
            REPORT_DIR / "transaction_reconciliation.csv",
            index=False
        )

        summary = pd.DataFrame([
            {"METRIC": "SOURCE_ROWS", "VALUE": len(raw)},
            {"METRIC": "CLEAN_ROWS", "VALUE": len(clean)},
            {"METRIC": "SET_ASIDE_ROWS", "VALUE": len(set_aside)},
            {
                "METRIC": "AMOUNT_MISMATCH_ROWS",
                "VALUE": int(clean["AMOUNT_MISMATCH"].sum())
            },
            {
                "METRIC": "UNRESOLVED_IDENTITIES",
                "VALUE": int(
                    (clean["IDENTITY_STATUS"] == "UNRESOLVED").sum()
                )
            }
        ])

        summary.to_csv(
            REPORT_DIR / "transaction_cleaning_summary.csv",
            index=False
        )

        print("\n========== CLEAN TRANSACTION BUILD ==========")
        print(f"Source rows: {len(raw):,}")
        print(f"Clean rows: {len(clean):,}")
        print(f"Set-aside rows: {len(set_aside):,}")
        print(
            "Amount mismatches flagged: "
            f"{int(clean['AMOUNT_MISMATCH'].sum()):,}"
        )
        print(f"Reconciliation: {len(raw)} = {accounted}")
        print("Reconciliation status: PASS")
        print("Privacy schema check: PASS")

        print("\nTables created:")
        print("transactions_clean")
        print("transactions_set_aside")

        print("\nReports generated:")
        print("transaction_reconciliation.csv")
        print("transaction_cleaning_summary.csv")

    finally:
        con.close()


if __name__ == "__main__":
    main()