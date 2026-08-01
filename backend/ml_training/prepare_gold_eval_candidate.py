import argparse
import csv
from collections import defaultdict
from pathlib import Path


FOUNDER_CRITICAL_LABELS = [
    "Governing Law",
    "Termination For Convenience",
    "Renewal Term",
    "Limitation Of Liability",
    "Cap On Liability",
    "Uncapped Liability",
    "Anti-Assignment",
    "Change Of Control",
    "IP Ownership Assignment",
    "Confidentiality",
    "Fees / Payment",
    "Data Protection",
    "Support / SLA",
    "Exclusivity",
    "Non-Compete",
    "Most Favored Nation",
    "Insurance",
    "License Grant",
    "Affiliate License-Licensee",
    "Affiliate License-Licensor",
    "Non-Transferable License",
    "Third Party Beneficiary",
    "Warranty Duration",
]


def main():
    parser = argparse.ArgumentParser(description="Prepare a founder-critical candidate gold evaluation slice from the review queue")
    parser.add_argument("--input-file", required=True)
    parser.add_argument("--output-file", required=True)
    parser.add_argument("--per-label", type=int, default=8)
    args = parser.parse_args()

    grouped = defaultdict(list)
    with Path(args.input_file).open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if row["clause_label"] in FOUNDER_CRITICAL_LABELS:
                grouped[row["clause_label"]].append(row)

    selected_rows = []
    for label in FOUNDER_CRITICAL_LABELS:
        rows = grouped.get(label, [])
        selected_rows.extend(rows[: args.per_label])

    output_path = Path(args.output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "row_id",
                "clause_text",
                "clause_label",
                "risk_label",
                "dataset_source",
                "source_file",
                "contract_filename",
                "label_origin",
                "annotation_quality",
                "provenance_tier",
                "jurisdiction",
                "contract_family",
                "review_priority",
                "confidence_score",
                "realism_score",
                "review_notes",
                "human_review_label",
                "human_review_risk_label",
                "review_status",
                "reviewer_notes",
            ],
        )
        writer.writeheader()
        for row in selected_rows:
            row = dict(row)
            row["human_review_label"] = ""
            row["human_review_risk_label"] = ""
            row["review_status"] = "pending"
            row["reviewer_notes"] = ""
            writer.writerow(row)

    print(f"Wrote {len(selected_rows)} candidate gold rows to {output_path}")


if __name__ == "__main__":
    main()
