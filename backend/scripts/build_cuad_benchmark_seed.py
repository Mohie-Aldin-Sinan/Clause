import argparse
import json
import re
from pathlib import Path

import openpyxl


DEFAULT_SOURCE_DIR = Path.home() / "Downloads" / "CUAD_v1" / "CUAD_v1" / "label_group_xlsx"
DEFAULT_OUTPUT_PATH = (
    Path(__file__).resolve().parents[1]
    / "ml_training"
    / "data"
    / "processed"
    / "benchmark_seed_cuad.json"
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
        "Cap on Liability": "Cap On Liability",
    },
    "Label Report - Non-Compete, Exclusivity, No-Solicit of Customers (Group 2).xlsx": {
        "Exclusivity": "Exclusivity",
        "No-Solicit of Customers": "No-Solicit Of Customers",
        "Non-Compete": "Non-Compete",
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
    text = text.replace("â€™", "'").replace("â€œ", '"').replace("â€\x9d", '"')
    text = re.sub(r"\(Page[s]?\s+\d+(?:-\d+)?\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\[[^\]]+\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def split_cell_into_clauses(text: str) -> list[str]:
    parts = re.split(r"\n\n+|\s{2,}|(?<=\.)\s+(?=[A-Z])", text)
    clauses = []
    for part in parts:
        cleaned = clean_text(part)
        if len(cleaned) >= 80:
            clauses.append(cleaned)
    return clauses


def benchmark_ok(clause_type: str, text: str) -> bool:
    lower = text.lower()

    if clause_type in {"Governing Law", "Insurance", "Third Party Beneficiary"}:
        return "sole discretion" not in lower and "at any time" not in lower
    if clause_type in {"Termination For Convenience", "Post-Termination Services"}:
        return "no obligation" not in lower and "remaining fees" not in lower and "immediately" not in lower
    if clause_type in {"Cap On Liability", "Audit Rights"}:
        return "without notice" not in lower and "unlimited" not in lower and "sole discretion" not in lower
    if clause_type == "IP Ownership Assignment":
        return "feedback" not in lower and "provider shall own" not in lower and "exclusive property of supplier" not in lower
    if clause_type in {"Anti-Assignment", "Change Of Control"}:
        return "material breach" not in lower and "immediate termination" not in lower and "sole discretion" not in lower
    if clause_type in {"Non-Compete", "Exclusivity", "No-Solicit Of Customers", "No-Solicit Of Employees"}:
        return "forever" not in lower and "worldwide" not in lower and "five years" not in lower
    if clause_type in {"Warranty Duration", "License Grant", "Non-Transferable License"}:
        return "as is" not in lower and "revoke" not in lower and "immediately" not in lower
    if clause_type in {"Covenant Not To Sue", "Most Favored Nation", "Non-Disparagement"}:
        return "forever" not in lower and "all known and unknown claims" not in lower and "best terms" not in lower
    return True


def extract_records_from_workbook(workbook_path: Path) -> list[dict]:
    workbook = openpyxl.load_workbook(workbook_path, read_only=True, data_only=True)
    sheet = workbook[workbook.sheetnames[0]]
    header = next(sheet.iter_rows(values_only=True))
    header_to_index = {str(value).strip(): idx for idx, value in enumerate(header) if value is not None}
    column_mapping = WORKBOOK_COLUMN_MAP.get(workbook_path.name, {})
    records = []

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
                if not benchmark_ok(clause_type, clause_text):
                    continue
                records.append(
                    {
                        "id": f"{clause_type.lower().replace(' ', '-').replace('/', '-')}-{len(records)+1}",
                        "clause_type": clause_type,
                        "text": clause_text,
                        "benchmark_text": clause_text,
                        "source": f"CUAD::{workbook_path.name}",
                        "tags": ["cuad", "seed", "real_clause"],
                        "contract_filename": str(filename),
                    }
                )

    workbook.close()
    return records


def dedupe(records: list[dict]) -> list[dict]:
    seen = set()
    output = []
    for record in records:
        key = (record["clause_type"], record["text"])
        if key in seen:
            continue
        seen.add(key)
        output.append(record)
    return output


def cap_per_clause_type(records: list[dict], limit: int = 80) -> list[dict]:
    buckets = {}
    output = []
    for record in records:
        clause_type = record["clause_type"]
        buckets.setdefault(clause_type, 0)
        if buckets[clause_type] >= limit:
            continue
        buckets[clause_type] += 1
        output.append(record)
    return output


def main():
    parser = argparse.ArgumentParser(description="Build a Qdrant benchmark seed set from CUAD workbooks")
    parser.add_argument("--source-dir", default=str(DEFAULT_SOURCE_DIR))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT_PATH))
    parser.add_argument("--limit-per-type", type=int, default=80)
    args = parser.parse_args()

    source_dir = Path(args.source_dir)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    all_records = []
    for workbook_name in WORKBOOK_COLUMN_MAP:
        workbook_path = source_dir / workbook_name
        if workbook_path.exists():
            all_records.extend(extract_records_from_workbook(workbook_path))

    records = cap_per_clause_type(dedupe(all_records), limit=args.limit_per_type)
    output_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {len(records)} benchmark records to {output_path}")


if __name__ == "__main__":
    main()
