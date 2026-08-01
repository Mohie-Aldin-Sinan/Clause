import argparse
import csv
import re
import random
from pathlib import Path

import openpyxl


DEFAULT_SOURCE_DIR = Path.home() / "Downloads" / "CUAD_v1" / "CUAD_v1" / "label_group_xlsx"
DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[1]
    / "ml_training"
    / "data"
    / "processed"
    / "risk_dataset_cuad_real.csv"
)


WORKBOOK_COLUMN_MAP = {
    "Label Report - Governing Law.xlsx": {"Governing Law": "Governing Law"},
    "Label Report - Insurance.xlsx": {"Insurance": "Insurance"},
    "Label Report - IP Ownership Assignment.xlsx": {"IP Ownership Assignment": "IP Ownership Assignment"},
    "Label Report - Audit Rights.xlsx": {"Audit Rights": "Audit Rights"},
    "Label Report - Termination for Convenience.xlsx": {"Termination for Convenience": "Termination For Convenience"},
    "Label Report - Warranty Duration.xlsx": {"Warranty Duration": "Warranty Duration"},
    "Label Report - Post-Termination Services.xlsx": {"Post-Termination Services": "Post-Termination Services"},
    "Label Report - Third Party Beneficiary.xlsx": {"Third Party Beneficiary": "Third Party Beneficiary"},
    "Label Report - No-Solicit of Employees.xlsx": {"No-Solicit of Employees": "No-Solicit Of Employees"},
    "Label Report - Non-Disparagement.xlsx": {"Non-Disparagement": "Non-Disparagement"},
    "Label Report - Most Favored Nation.xlsx": {"Most Favored Nation": "Most Favored Nation"},
    "Label Report - Anti-assignment, CIC (Group 3).xlsx": {
        "Anti-Assignment": "Anti-Assignment",
        "Change of Control": "Change Of Control",
    },
    "Label Report - Uncapped Liability (Group 5).xlsx": {
        "Uncapped Liability": "Uncapped Liability",
        "Cap on Liability": "Cap On Liability",
    },
    "Label Report - Non-Compete, Exclusivity, No-Solicit of Customers (Group 2).xlsx": {
        "Non-Compete": "Non-Compete",
        "Exclusivity": "Exclusivity",
        "No-Solicit of Customers": "No-Solicit Of Customers",
    },
    "Label Report - Licenses (Group 4).xlsx": {
        "License Grant": "License Grant",
        "Non-Transferable License": "Non-Transferable License",
        "Affiliate License-Licensor": "Affiliate License-Licensor",
        "Affiliate License-Licensee": "Affiliate License-Licensee",
        "Irrevocability or Perpetual License": "Irrevocability Or Perpetual License",
    },
    "Label Report - Covenant not to Sue_ Release of Claims.xlsx": {
        "Covenant Not to Sue/Release of Claims": "Covenant Not To Sue",
    },
}


def clean_text(text: str) -> str:
    text = text.replace("\xa0", " ")
    text = text.replace("‚Дъ", '"').replace("‚Дщ", '"')
    text = re.sub(r"\(Page\s+\d+\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[[^\]]+\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_cell_into_clauses(text: str) -> list[str]:
    parts = re.split(r"\s{2,}|(?<=\.)\s+(?=[A-Z])", text)
    clauses = []
    for part in parts:
        cleaned = clean_text(part)
        if len(cleaned) >= 60:
            clauses.append(cleaned)
    return clauses


def label_for_clause(clause_type: str, text: str) -> int:
    lower = text.lower()

    if clause_type == "Uncapped Liability":
        return 1
    if clause_type == "Cap On Liability":
        if any(token in lower for token in ["sole discretion", "only company", "only provider", "only licensor"]):
            return 1
        return 0
    if clause_type == "Governing Law":
        if any(token in lower for token in ["sole discretion", "any forum", "any jurisdiction selected", "provider may change"]):
            return 1
        return 0
    if clause_type == "Termination For Convenience":
        if any(token in lower for token in ["only provider", "only company", "no corresponding right", "remaining fees", "full contract term"]):
            return 1
        return 0
    if clause_type == "Audit Rights":
        if any(token in lower for token in ["at any time", "without notice", "unlimited", "at customer's expense", "all records", "systems, facilities"]):
            return 1
        return 0
    if clause_type == "Insurance":
        if any(token in lower for token in ["sole discretion", "at any time", "unlimited insurance", "all affiliates"]):
            return 1
        return 0
    if clause_type == "IP Ownership Assignment":
        if any(token in lower for token in ["provider shall own", "supplier shall own", "feedback", "all intellectual property", "exclusive property of supplier"]):
            return 1
        return 0
    if clause_type == "Post-Termination Services":
        if any(token in lower for token in ["no obligation", "delete customer data", "no migration support", "immediately disable", "destroyed instantly"]):
            return 1
        return 0
    if clause_type == "Third Party Beneficiary":
        if any(token in lower for token in ["affiliates", "licensors", "contractors", "third party beneficiaries", "enforce this agreement"]):
            return 1
        return 0
    if clause_type == "No-Solicit Of Employees":
        if any(token in lower for token in ["five years", "forever", "all employees worldwide", "all former", "indefinitely"]):
            return 1
        return 0
    if clause_type == "Non-Disparagement":
        if any(token in lower for token in ["whether true or false", "forever", "any manner whatsoever", "truthful statements"]):
            return 1
        return 0
    if clause_type == "Most Favored Nation":
        if any(token in lower for token in ["best terms", "automatically", "third party better pricing", "future offerings"]):
            return 1
        return 0
    if clause_type == "Anti-Assignment":
        if any(token in lower for token in ["void", "sole discretion", "material breach", "operation of law", "without consent"]):
            return 1
        return 0
    if clause_type == "Change Of Control":
        if any(token in lower for token in ["requires prior written consent", "immediate termination", "grounds for termination", "beneficial ownership"]):
            return 1
        return 0
    if clause_type == "Non-Compete":
        if any(token in lower for token in ["worldwide", "three years", "five years", "competing business", "investor"]):
            return 1
        return 0
    if clause_type == "Exclusivity":
        if any(token in lower for token in ["exclusively", "all requirements", "competing vendor", "material breach", "worldwide"]):
            return 1
        return 0
    if clause_type == "No-Solicit Of Customers":
        if any(token in lower for token in ["all customers", "forever", "worldwide"]):
            return 1
        return 0
    if clause_type == "Warranty Duration":
        if any(token in lower for token in ["as is", "no warranty", "five days", "expires immediately", "disclaims all warranties"]):
            return 1
        return 0
    if clause_type == "License Grant":
        if any(token in lower for token in ["revoke", "sole discretion", "without refund", "suspend or modify"]):
            return 1
        return 0
    if clause_type == "Non-Transferable License":
        if any(token in lower for token in ["terminates automatically", "under any circumstances", "void the license", "not permit any group entity"]):
            return 1
        return 0
    if clause_type == "Covenant Not To Sue":
        if any(token in lower for token in ["all known and unknown claims", "never", "forever", "all future claims"]):
            return 1
        return 0
    return 0


def extract_rows_from_workbook(workbook_path: Path) -> list[dict]:
    workbook = openpyxl.load_workbook(workbook_path, read_only=True, data_only=True)
    sheet = workbook[workbook.sheetnames[0]]
    header = next(sheet.iter_rows(values_only=True))
    header_to_index = {str(value).strip(): idx for idx, value in enumerate(header) if value is not None}

    column_mapping = WORKBOOK_COLUMN_MAP.get(workbook_path.name, {})
    rows = []

    for row in sheet.iter_rows(values_only=True):
        filename = row[0] if len(row) > 0 else None
        if not filename or filename == "Filename":
            continue

        for source_column, clause_type in column_mapping.items():
            column_index = header_to_index.get(source_column)
            if column_index is None or column_index >= len(row):
                continue
            cell_value = row[column_index]
            if not cell_value:
                continue

            for clause_text in split_cell_into_clauses(str(cell_value)):
                rows.append(
                    {
                        "source_file": workbook_path.name,
                        "contract_filename": str(filename),
                        "clause_text": clause_text,
                        "clause_type": clause_type,
                        "risk_label": label_for_clause(clause_type, clause_text),
                    }
                )

    workbook.close()
    return rows


def deduplicate_rows(rows: list[dict]) -> list[dict]:
    seen = set()
    deduped = []
    for row in rows:
        key = (row["clause_type"], row["clause_text"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped


def balance_rows(rows: list[dict], negative_ratio: int = 2) -> list[dict]:
    grouped = {}
    for row in rows:
        grouped.setdefault(row["clause_type"], {"0": [], "1": []})
        grouped[row["clause_type"]][str(row["risk_label"])].append(row)

    balanced = []
    random.seed(42)

    for clause_type, buckets in grouped.items():
        positives = buckets["1"]
        negatives = buckets["0"]

        if not positives:
            sample_size = min(len(negatives), 40)
            balanced.extend(random.sample(negatives, sample_size))
            continue

        balanced.extend(positives)
        target_negatives = min(len(negatives), max(len(positives) * negative_ratio, len(positives)))
        balanced.extend(random.sample(negatives, target_negatives))

    random.shuffle(balanced)
    return balanced


def main():
    parser = argparse.ArgumentParser(description="Build a real-clause risk dataset from CUAD label workbooks")
    parser.add_argument("--source-dir", default=str(DEFAULT_SOURCE_DIR))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT_PATH))
    parser.add_argument("--balance", action="store_true", help="Downsample negatives for a more trainable dataset")
    parser.add_argument("--negative-ratio", type=int, default=2, help="Negative to positive ratio when balancing")
    args = parser.parse_args()

    source_dir = Path(args.source_dir)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    all_rows = []
    for workbook_name in WORKBOOK_COLUMN_MAP:
        workbook_path = source_dir / workbook_name
        if not workbook_path.exists():
            continue
        all_rows.extend(extract_rows_from_workbook(workbook_path))

    dataset_rows = deduplicate_rows(all_rows)
    if args.balance:
        dataset_rows = balance_rows(dataset_rows, negative_ratio=max(1, args.negative_ratio))

    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["clause_text", "clause_type", "risk_label", "source_file", "contract_filename"],
        )
        writer.writeheader()
        writer.writerows(dataset_rows)

    print(f"Wrote {len(dataset_rows)} rows to {output_path}")


if __name__ == "__main__":
    main()
