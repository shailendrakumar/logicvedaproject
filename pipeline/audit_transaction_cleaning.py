from pathlib import Path
import re
import sys

import duckdb
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/clean/harvestiq.duckdb"
CONFIG = ROOT / "config/transaction_cleaning_rules.yml"
REPORTS = ROOT / "reports/quality"

REPORTS.mkdir(parents=True, exist_ok=True)

with open(CONFIG, encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

con = duckdb.connect(str(DB), read_only=True)

raw = con.execute("""
    SELECT * FROM transactions_raw
    ORDER BY SOURCE_FILE, SOURCE_ROW_NUMBER
""").fetchdf()

clean = con.execute("SELECT * FROM transactions_clean").fetchdf()
aside = con.execute("SELECT * FROM transactions_set_aside").fetchdf()

con.close()

def num(value):
    result = pd.to_numeric(
        pd.Series([value]).astype(str).str.replace(",", "", regex=False),
        errors="coerce"
    ).iloc[0]
    return None if pd.isna(result) else float(result)

def ref(row):
    return f"{row['SOURCE_FILE']}::{int(row['SOURCE_ROW_NUMBER']):06d}"

raw["ROW_REF"] = raw.apply(ref, axis=1)

clean_raw = clean.merge(
    raw,
    on="ROW_REF",
    how="left",
    suffixes=("_CLEAN", "_RAW"),
    validate="one_to_one"
)

# Independent quantity and rate calculations
def expected_quantity(row):
    qty = num(row["QTY"])
    unit = str(row["UNIT_RAW"]).strip().upper()

    if qty is None:
        return None

    if unit in ("BAGS", "GONYA"):
        remarks = str(row.get("REMARKS", "")).lower()
        match = re.search(r"(\d+(?:\.\d+)?)\s*kg\b", remarks)

        if match:
            weight = float(match.group(1))
        elif re.search(r"\b(kg|kilo|kilogram)\b", remarks):
            return None
        else:
            key = (
                "default_bag_weight_kg"
                if unit == "BAGS"
                else "default_gonya_weight_kg"
            )
            weight = float(cfg["quantity"][key])

        return qty * weight / 100

    conversion = cfg["quantity"]["conversions"].get(unit)
    if not conversion:
        return None

    return (
        qty * float(conversion["multiplier"])
        / float(conversion["divisor"])
    )

def expected_rate(value):
    rate = num(value)
    if rate is None:
        return None

    if rate < float(cfg["rate"]["threshold"]):
        return rate * float(cfg["rate"]["below_threshold_multiplier"])

    return rate

clean_raw["EXPECTED_QTY_QTL"] = clean_raw.apply(
    expected_quantity, axis=1
)
clean_raw["EXPECTED_RATE_QTL"] = clean_raw["RATE"].apply(
    expected_rate
)

clean_raw["QTY_DIFF"] = (
    clean_raw["QTY_QTL"] - clean_raw["EXPECTED_QTY_QTL"]
).abs()

clean_raw["RATE_DIFF"] = (
    clean_raw["RATE_QTL"] - clean_raw["EXPECTED_RATE_QTL"]
).abs()

clean_raw["EXPECTED_AMOUNT"] = (
    clean_raw["EXPECTED_QTY_QTL"]
    * clean_raw["EXPECTED_RATE_QTL"]
)

clean_raw["ABS_AMOUNT_DIFF"] = (
    clean_raw["SOURCE_AMOUNT"] - clean_raw["EXPECTED_AMOUNT"]
).abs()

clean_raw["EXPECTED_AMOUNT_MISMATCH"] = (
    clean_raw["ABS_AMOUNT_DIFF"] > 1.0
)

# Test whether stored mismatch flags match independent calculation
flag_consistent = (
    clean_raw["AMOUNT_MISMATCH"]
    == clean_raw["EXPECTED_AMOUNT_MISMATCH"]
).all()

# Aggregate amount analysis by source unit and transaction type
grouped = clean_raw.groupby(
    ["UNIT_RAW", "TYPE"], dropna=False
).agg(
    ROWS=("ROW_REF", "count"),
    MISMATCH_ROWS=("EXPECTED_AMOUNT_MISMATCH", "sum"),
    MEAN_ABSOLUTE_DIFFERENCE=("ABS_AMOUNT_DIFF", "mean"),
    MEDIAN_ABSOLUTE_DIFFERENCE=("ABS_AMOUNT_DIFF", "median"),
).reset_index()

grouped["MISMATCH_PERCENT"] = (
    grouped["MISMATCH_ROWS"] / grouped["ROWS"] * 100
).round(2)

grouped.to_csv(
    REPORTS / "transaction_amount_mismatch_analysis.csv",
    index=False
)

conversion = clean_raw.groupby(
    "UNIT_RAW", dropna=False
).agg(
    ROWS=("ROW_REF", "count"),
    QTY_CHECK_FAILURES=("QTY_DIFF", lambda x: (x > 0.000001).sum()),
    RATE_CHECK_FAILURES=("RATE_DIFF", lambda x: (x > 0.000001).sum()),
    UNVERIFIABLE_QTY=("EXPECTED_QTY_QTL", lambda x: x.isna().sum()),
).reset_index()

conversion.to_csv(
    REPORTS / "transaction_conversion_audit.csv",
    index=False
)

# Test alternative amount calculation formulas
raw_qty = clean_raw["QTY"].apply(num)
raw_rate = clean_raw["RATE"].apply(num)
source_amount = clean_raw["AMOUNT"].apply(num)

formula_results = {
    "RAW_QTY_X_RAW_RATE": raw_qty * raw_rate,
    "NORMALIZED_QTY_X_RAW_RATE":
        clean_raw["EXPECTED_QTY_QTL"] * raw_rate,
    "RAW_QTY_X_NORMALIZED_RATE":
        raw_qty * clean_raw["EXPECTED_RATE_QTL"],
    "NORMALIZED_QTY_X_NORMALIZED_RATE":
        clean_raw["EXPECTED_AMOUNT"],
}

formula_summary = []

for name, values in formula_results.items():
    differences = (source_amount - values).abs()
    formula_summary.append({
        "FORMULA": name,
        "ROWS_TESTED": int(differences.notna().sum()),
        "MATCH_WITHIN_1_RUPEE": int((differences <= 1).sum()),
        "MISMATCH_ROWS": int((differences > 1).sum()),
        "MEAN_ABSOLUTE_DIFFERENCE": differences.mean(),
    })

pd.DataFrame(formula_summary).to_csv(
    REPORTS / "transaction_amount_formula_comparison.csv",
    index=False
)

# Source row reconciliation
raw_refs = set(raw["ROW_REF"])
clean_refs = set(clean["ROW_REF"])
aside_refs = set(aside["ROW_REF"])

# Privacy audit: column and exact-value checks
forbidden = {
    "PARTY_NAME", "MOBILE", "VILLAGE", "REMARKS",
    "PARTY_ADDRESS", "ADDRESS", "PARTY_CODE"
}

schema_safe = (
    not (forbidden & set(clean.columns))
    and not (forbidden & set(aside.columns))
)

output_text = set()

for frame in (clean, aside):
    for column in frame.select_dtypes(include=["object"]).columns:
        output_text.update(
            str(v).strip()
            for v in frame[column].dropna()
            if len(str(v).strip()) >= 4
        )

names = {
    str(v).strip()
    for v in raw["PARTY_NAME"].dropna()
    if len(str(v).strip()) >= 5
}

mobile_values = {
    re.sub(r"\D", "", str(v))
    for v in raw["MOBILE"].dropna()
    if len(re.sub(r"\D", "", str(v))) >= 10
}

name_leaks = names & output_text
mobile_leaks = mobile_values & {
    re.sub(r"\D", "", v) for v in output_text
}

privacy_value_safe = not name_leaks and not mobile_leaks

checks = {
    "Source row count is 3747": len(raw) == 3747,
    "All source rows accounted for":
        len(clean) + len(aside) == len(raw),
    "No overlapping clean and set-aside references":
        clean_refs.isdisjoint(aside_refs),
    "Every raw reference accounted for":
        clean_refs | aside_refs == raw_refs,
    "No duplicate clean references":
        len(clean_refs) == len(clean),
    "No duplicate set-aside references":
        len(aside_refs) == len(aside),
    "Quantity conversion independently verified":
        (clean_raw["QTY_DIFF"].fillna(999) <= 0.000001).all(),
    "Rate normalization independently verified":
        (clean_raw["RATE_DIFF"].fillna(999) <= 0.000001).all(),
    "Mismatch flags consistent":
        flag_consistent,
    "Privacy schema check": schema_safe,
    "Exact personal-value leak scan": privacy_value_safe,
}

print("\n========== TRANSACTION CLEANING AUDIT ==========")
print("Source rows:", len(raw))
print("Clean rows:", len(clean))
print("Set-aside rows:", len(aside))
print("Amount mismatch rows:", int(clean_raw["EXPECTED_AMOUNT_MISMATCH"].sum()))

print("\n========== AMOUNT ANALYSIS BY UNIT / TYPE ==========")
print(grouped.to_string(index=False))

print("\n========== CONVERSION AUDIT ==========")
print(conversion.to_string(index=False))

print("\n========== AMOUNT FORMULA COMPARISON ==========")
print(pd.DataFrame(formula_summary).to_string(index=False))

print("\n========== FINAL CHECKS ==========")
for name, passed in checks.items():
    print(("PASS" if passed else "FAIL"), "|", name)

print("\nReports saved in:", REPORTS)

if not all(checks.values()):
    print("\nAUDIT NEEDS REVIEW. Do not mark transaction cleaning complete.")
    sys.exit(1)

print("\nALL AUDIT CHECKS PASSED.")
