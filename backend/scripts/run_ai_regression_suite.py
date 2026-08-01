import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.clause_classifier import classifier
from app.ml.risk_scorer import risk_scorer


FIXTURES = [
    {
        "name": "fees_payment_standard",
        "text": "Customer shall pay all undisputed invoices within thirty (30) days of receipt of a valid tax invoice. All fees are exclusive of GST.",
        "expected_label": "Fees / Payment",
        "allowed_sources": {"ml_model", "hybrid_rule_override"},
        "risk_range": (0.0, 0.35),
    },
    {
        "name": "exclusive_vendor_lockin",
        "text": "Customer agrees that Vendor shall be its exclusive provider for the Services and Customer shall not engage any alternate vendor for all current and future initiatives during the Term.",
        "expected_label": "Exclusivity",
        "allowed_sources": {"ml_model", "hybrid_rule_override"},
        "risk_range": (0.55, 1.0),
    },
    {
        "name": "anti_assignment_strict",
        "text": "Neither party may assign this Agreement without the other party's prior written consent. Any attempted assignment in violation of this clause is void. The Company may withhold consent in its sole discretion.",
        "expected_label": "Anti-Assignment",
        "allowed_sources": {"ml_model", "hybrid_rule_override"},
        "risk_range": (0.5, 1.0),
    },
    {
        "name": "liability_cap_mutual",
        "text": "In no event shall either party's aggregate liability exceed the fees paid by Customer under this Agreement during the twelve (12) months preceding the claim, except for fraud or wilful misconduct.",
        "expected_label": "Cap On Liability",
        "allowed_sources": {"ml_model", "hybrid_rule_override"},
        "risk_range": (0.0, 0.35),
    },
    {
        "name": "termination_mutual_convenience",
        "text": "Either party may terminate this Agreement for convenience upon thirty (30) days' prior written notice to the other party.",
        "expected_label": "Termination For Convenience",
        "allowed_sources": {"ml_model", "hybrid_rule_override"},
        "risk_range": (0.0, 0.4),
    },
    {
        "name": "data_protection_safe",
        "text": "Processor shall process personal data only on documented instructions and in compliance with applicable Indian data protection law.",
        "expected_label": "Data Protection",
        "allowed_sources": {"ml_model", "hybrid_rule_override"},
        "risk_range": (0.0, 0.35),
    },
    {
        "name": "non_compete_harsh",
        "text": "For three years after termination, Vendor shall not directly or indirectly provide any competing business offering to any customer in India.",
        "expected_label": "Non-Compete",
        "allowed_sources": {"ml_model", "hybrid_rule_override"},
        "risk_range": (0.4, 1.0),
    },
]


def evaluate_fixture(fixture: dict) -> dict:
    classification = classifier.classify(fixture["text"])
    risk = risk_scorer.score_with_details(fixture["text"], classification["primary_category"])

    label_pass = classification["primary_category"] == fixture["expected_label"]
    source_pass = classification.get("inference_source") in fixture["allowed_sources"]
    low, high = fixture["risk_range"]
    risk_value = risk["risk_score"]
    risk_pass = low <= risk_value <= high

    return {
        "name": fixture["name"],
        "expected_label": fixture["expected_label"],
        "predicted_label": classification["primary_category"],
        "inference_source": classification.get("inference_source"),
        "top_score": round(classification.get("top_score", 0.0), 3),
        "risk_score": risk_value,
        "risk_level": risk["risk_level"],
        "label_pass": label_pass,
        "source_pass": source_pass,
        "risk_pass": risk_pass,
        "passed": label_pass and source_pass and risk_pass,
    }


def main() -> int:
    results = [evaluate_fixture(fixture) for fixture in FIXTURES]
    passed = sum(1 for result in results if result["passed"])
    summary = {
        "passed": passed,
        "total": len(results),
        "success": passed == len(results),
        "results": results,
    }

    print(json.dumps(summary, indent=2))
    return 0 if summary["success"] else 1


if __name__ == "__main__":
    sys.exit(main())
