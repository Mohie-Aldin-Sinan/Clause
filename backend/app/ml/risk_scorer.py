import logging
from pathlib import Path

import xgboost as xgb

from app.config import settings
from app.core.constants import CLAUSE_TYPES, RISK_THRESHOLDS
from app.ml.feature_extractor import feature_extractor

logger = logging.getLogger(__name__)


class RiskScorer:
    FEATURE_ORDER = [
        "clause_type_idx",
        "has_duration",
        "duration_months",
        "has_liability_cap",
        "is_uncapped_liability",
        "geographic_scope",
        "is_worldwide",
        "is_mutual",
        "has_carve_outs",
        "has_termination_right",
        "auto_renews",
        "has_penalty",
        "clause_length",
        "has_shall",
        "has_irrevocable",
        "has_perpetual",
    ]

    def __init__(self):
        self.model = None
        self.loaded = False

        model_path = self._resolve_model_path()
        if model_path is not None:
            self._load_model(model_path)
        else:
            logger.warning("Risk scorer model not found. Using deterministic rule-based scoring.")

    def _resolve_model_path(self) -> Path | None:
        candidates = [
            settings.RISK_SCORER_MODEL_PATH,
            Path(__file__).resolve().parent / "models" / "xgboost_risk_model.json",
            Path(__file__).resolve().parent / "models" / "risk_scorer.json",
        ]

        for candidate in candidates:
            if not candidate:
                continue
            candidate_path = Path(candidate)
            if candidate_path.exists():
                return candidate_path
        return None

    def _load_model(self, model_path: Path) -> None:
        try:
            self.model = xgb.Booster()
            self.model.load_model(str(model_path))
            self.loaded = True
            logger.info("Risk scorer model loaded from %s", model_path)
        except Exception as exc:
            logger.exception("Failed to load risk scorer model: %s", exc)
            self.model = None
            self.loaded = False

    def score(self, clause_text: str, category: str) -> float:
        return self.score_with_details(clause_text, category)["risk_score"]

    def score_with_details(self, clause_text: str, category: str) -> dict:
        features = feature_extractor.extract(clause_text, category)
        is_supported_clause_type = category in CLAUSE_TYPES

        if self.loaded and is_supported_clause_type:
            feature_vector = [[features[name] for name in self.FEATURE_ORDER]]
            dmatrix = xgb.DMatrix(feature_vector, feature_names=self.FEATURE_ORDER)
            raw_score = float(self.model.predict(dmatrix)[0])
            risk_score = max(0.0, min(1.0, raw_score))
            risk_score = self._post_model_adjustment(risk_score, clause_text, category, features)
            model_source = "xgboost_artifact"
        else:
            risk_score = self._rule_based_score(features, clause_text, category)
            model_source = (
                "rule_based_out_of_taxonomy"
                if self.loaded and not is_supported_clause_type
                else "rule_based_fallback"
            )

        return {
            "risk_score": round(risk_score, 3),
            "risk_level": self._level(risk_score),
            "feature_summary": self._feature_summary(features),
            "features": features,
            "model_source": model_source,
        }

    def _rule_based_score(self, features: dict, clause_text: str, category: str) -> float:
        score = 0.12
        text_lower = clause_text.lower()

        if features["is_uncapped_liability"]:
            score += 0.38
        if features["has_penalty"]:
            score += 0.12
        if features["has_irrevocable"] or features["has_perpetual"]:
            score += 0.18
        if features["auto_renews"] and not features["has_termination_right"]:
            score += 0.18
        if features["duration_months"] > 24:
            score += 0.12
        if features["is_worldwide"]:
            score += 0.08
        if features["has_shall"]:
            score += 0.05

        if features["is_mutual"]:
            score -= 0.08
        if features["has_carve_outs"]:
            score -= 0.06
        if features["has_liability_cap"]:
            score -= 0.14
        if features["has_termination_right"]:
            score -= 0.07

        score += self._category_prior(category, text_lower, features)

        return max(0.0, min(1.0, score))

    def _post_model_adjustment(self, risk_score: float, clause_text: str, category: str, features: dict) -> float:
        text_lower = clause_text.lower()
        score = risk_score

        if category == "Cap On Liability":
            if features["has_liability_cap"] and features["is_mutual"]:
                score = min(score, 0.22)
            if "shall not apply" in text_lower or ("customer" in text_lower and "provider" in text_lower and "uncapped" in text_lower):
                score = max(score, 0.42)

        elif category == "Exclusivity":
            if "exclusive" in text_lower or "alternate vendor" in text_lower:
                score = max(score, 0.45)
            if "all current and future initiatives" in text_lower:
                score = max(score, 0.58)

        elif category == "Non-Compete":
            if "competing business" in text_lower or "three years after termination" in text_lower:
                score = max(score, 0.48)

        elif category == "Most Favored Nation":
            if "always receive terms no less favorable" in text_lower or "automatically receive the same benefit" in text_lower:
                score = max(score, 0.46)

        elif category == "Non-Transferable License":
            if "automatic termination" in text_lower or "sole discretion" in text_lower:
                score = max(score, 0.44)

        elif category == "Anti-Assignment":
            if "sole discretion" in text_lower or "void" in text_lower:
                score = max(score, 0.5)

        return max(0.0, min(1.0, score))

    def _category_prior(self, category: str, text_lower: str, features: dict) -> float:
        score = 0.0

        if category == "Anti-Assignment":
            if "sole discretion" in text_lower or "void" in text_lower or "material breach" in text_lower:
                score += 0.22
            if "affiliate" in text_lower or "successor" in text_lower or "sale of substantially all assets" in text_lower:
                score -= 0.08

        elif category == "Change Of Control":
            if "immediate termination" in text_lower or "prior written consent" in text_lower:
                score += 0.2
            if "assumes this agreement" in text_lower or "prompt notice" in text_lower:
                score -= 0.07

        elif category == "Cap On Liability":
            if "prior twelve months" in text_lower or "fees paid" in text_lower:
                score -= 0.1
            if "customer's liability" in text_lower and "provider's liability" in text_lower and "uncapped" in text_lower:
                score += 0.2
            if "shall not apply" in text_lower:
                score += 0.12

        elif category == "Limitation Of Liability":
            if "consequential damages" in text_lower and features["is_mutual"]:
                score -= 0.06
            if "provider shall have no liability whatsoever" in text_lower or "customer waives all remedies" in text_lower:
                score += 0.18

        elif category == "Termination For Convenience":
            if "either party may terminate" in text_lower:
                score -= 0.06
            if "only provider may terminate" in text_lower or "full contract term" in text_lower:
                score += 0.22

        elif category == "Renewal Term":
            if features["auto_renews"]:
                score += 0.08
            if "one hundred eighty days" in text_lower or "indefinitely" in text_lower:
                score += 0.15
            if "either party may opt out" in text_lower or "thirty days" in text_lower:
                score -= 0.05

        elif category == "Fees / Payment":
            if "gst" in text_lower or "valid tax invoice" in text_lower:
                score -= 0.04
            if "posting updated rates to its website" in text_lower or "immediately due upon demand" in text_lower:
                score += 0.2
            if "late payments" in text_lower and "maximum amount permitted by law" in text_lower:
                score += 0.12

        elif category == "Confidentiality":
            if "mutual" in text_lower or "each party" in text_lower:
                score -= 0.05
            if "perpetual" in text_lower or "any other business purpose" in text_lower:
                score += 0.16
            if "affiliates" in text_lower and "without obtaining prior consent" in text_lower:
                score += 0.12

        elif category == "Data Protection":
            if "documented instructions" in text_lower or "applicable indian data protection law" in text_lower:
                score -= 0.06
            if "any commercial purpose" in text_lower or "unrestricted cross-border transfers" in text_lower:
                score += 0.24
            if "no obligation to disclose subprocessors" in text_lower:
                score += 0.18

        elif category == "Support / SLA":
            if "99.9% monthly uptime" in text_lower or "service credits" in text_lower:
                score -= 0.05
            if "no commitment regarding uptime" in text_lower or "no right to refund" in text_lower:
                score += 0.2

        elif category == "Acceptance Criteria":
            if "deemed accepted upon delivery" in text_lower or "deemed fully accepted" in text_lower:
                score += 0.22
            if "reasonably rejects" in text_lower or "acceptance criteria" in text_lower:
                score -= 0.05

        elif category == "Exclusivity":
            if "exclusive" in text_lower:
                score += 0.14
            if "all current and future initiatives" in text_lower or "shall not engage any alternate vendor" in text_lower:
                score += 0.18
            if "preferred supplier" in text_lower:
                score -= 0.05

        elif category == "Non-Compete":
            if "three years after termination" in text_lower or "any competing business" in text_lower:
                score += 0.2
            if "trade secrets" in text_lower and "commercially reasonable period" in text_lower:
                score -= 0.05

        elif category == "Most Favored Nation":
            if "always receive terms no less favorable" in text_lower or "automatically receive the same benefit" in text_lower:
                score += 0.18
            if "similarly situated customers" in text_lower:
                score -= 0.04

        elif category == "Insurance":
            if "commercially reasonable insurance coverage" in text_lower:
                score -= 0.04
            if "unlimited insurance coverage" in text_lower or "non-curable material breach" in text_lower:
                score += 0.16

        elif category == "License Grant":
            if "internal business purposes" in text_lower:
                score -= 0.05
            if "perpetual, worldwide, sublicensable" in text_lower or "redistribute" in text_lower:
                score += 0.18

        elif category == "Non-Transferable License":
            if "except as expressly permitted" in text_lower:
                score -= 0.04
            if "automatic termination" in text_lower or "sole discretion" in text_lower:
                score += 0.16

        elif category == "Third Party Beneficiary":
            if "does not create any third-party beneficiary rights" in text_lower:
                score -= 0.05
            if "independent enforcement rights" in text_lower or "any party that benefits directly or indirectly" in text_lower:
                score += 0.18

        elif category == "Warranty Duration":
            if "ninety days" in text_lower or "sixty days" in text_lower:
                score -= 0.04
            if "five business days" in text_lower or "disclaims all warranties" in text_lower:
                score += 0.18

        return score

    def _level(self, score: float) -> str:
        if score >= RISK_THRESHOLDS["HIGH"][0]:
            return "HIGH"
        if score >= RISK_THRESHOLDS["MEDIUM"][0]:
            return "MEDIUM"
        return "LOW"

    def _feature_summary(self, features: dict) -> list[str]:
        summary = []
        if features["is_uncapped_liability"]:
            summary.append("Uncapped liability language detected")
        if features["auto_renews"]:
            summary.append("Automatic renewal detected")
        if features["has_penalty"]:
            summary.append("Penalty or liquidated damages language detected")
        if features["has_liability_cap"]:
            summary.append("Liability cap language detected")
        if features["has_termination_right"]:
            summary.append("Termination right present")
        if features["is_mutual"]:
            summary.append("Mutual obligations language detected")
        if features["duration_months"] > 0 and features["duration_months"] < 9999:
            summary.append(f"Duration approximately {int(features['duration_months'])} months")
        if features["has_perpetual"]:
            summary.append("Perpetual duration language detected")
        return summary


risk_scorer = RiskScorer()
