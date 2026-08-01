import logging
from typing import Any

from sqlalchemy.orm import Session

from app.models.negotiation import NegotiationOutcome
from app.models.playbook import CommunityBenchmark, LearnedSuggestion, PlaybookRule

logger = logging.getLogger(__name__)


class PlaybookService:
    """
    Three-layer playbook engine:
    1. Personal rules created by the founder
    2. Learned suggestions derived from repeated rejections
    3. Community benchmarks aggregated from anonymized negotiation outcomes
    """

    @staticmethod
    def serialize_rule(rule: PlaybookRule) -> dict[str, Any]:
        return {
            "id": rule.id,
            "clause_type": rule.clause_type,
            "condition": rule.condition,
            "threshold": rule.threshold,
            "action": rule.action,
            "is_active": rule.is_active,
        }

    @staticmethod
    def serialize_learned_suggestion(suggestion: LearnedSuggestion) -> dict[str, Any]:
        return {
            "id": suggestion.id,
            "clause_type": suggestion.clause_type,
            "rejection_count": suggestion.rejection_count,
            "suggested_rule": suggestion.suggested_rule,
            "is_accepted": suggestion.is_accepted,
        }

    @staticmethod
    def serialize_community_benchmark(benchmark: CommunityBenchmark) -> dict[str, Any]:
        return {
            "average_risk_score": benchmark.average_risk_score,
            "common_language": benchmark.common_language,
            "benchmark_text": benchmark.benchmark_text,
        }

    def get_active_rules(self, user_id: int, db: Session) -> list[PlaybookRule]:
        return (
            db.query(PlaybookRule)
            .filter(PlaybookRule.user_id == user_id, PlaybookRule.is_active.is_(True))
            .order_by(PlaybookRule.clause_type.asc(), PlaybookRule.id.asc())
            .all()
        )

    def get_learned_suggestions(self, user_id: int, db: Session) -> list[LearnedSuggestion]:
        return (
            db.query(LearnedSuggestion)
            .filter(
                LearnedSuggestion.user_id == user_id,
                LearnedSuggestion.rejection_count >= 3,
            )
            .order_by(LearnedSuggestion.rejection_count.desc(), LearnedSuggestion.id.desc())
            .all()
        )

    def get_community_benchmarks_by_types(
        self,
        clause_types: list[str],
        db: Session,
    ) -> dict[str, dict[str, Any]]:
        if not clause_types:
            return {}

        benchmarks = (
            db.query(CommunityBenchmark)
            .filter(CommunityBenchmark.clause_type.in_(sorted(set(clause_types))))
            .all()
        )
        return {
            benchmark.clause_type: self.serialize_community_benchmark(benchmark)
            for benchmark in benchmarks
        }

    def build_playbook_context(self, user_id: int, db: Session) -> dict[str, Any]:
        active_rules = self.get_active_rules(user_id, db)
        learned_suggestions = self.get_learned_suggestions(user_id, db)

        return {
            "personal_playbook_rules": [self.serialize_rule(rule) for rule in active_rules],
            "learned_suggestions": [
                self.serialize_learned_suggestion(suggestion)
                for suggestion in learned_suggestions
            ],
        }

    @staticmethod
    def _matches_condition(
        condition: str,
        clause_text: str,
        risk_score: float,
        threshold: float | None,
    ) -> bool:
        normalized = (condition or "").strip().lower()
        if not normalized:
            return False

        if normalized == "always":
            return True

        if normalized.startswith("contains "):
            keyword = normalized.replace("contains ", "", 1).strip("'\" ")
            return bool(keyword) and keyword in clause_text

        if normalized.startswith("not_contains "):
            keyword = normalized.replace("not_contains ", "", 1).strip("'\" ")
            return bool(keyword) and keyword not in clause_text

        if normalized == "is_mutual":
            return "mutual" in clause_text or "each party" in clause_text

        if normalized == "is_one_sided":
            return "sole discretion" in clause_text or "only provider" in clause_text

        if normalized == "auto_renews":
            return any(
                marker in clause_text
                for marker in ("auto-renew", "automatically renew", "renew unless")
            )

        if normalized == "requires_legal_review":
            return risk_score >= (threshold if threshold is not None else 0.65)

        if normalized.startswith("risk_above"):
            return threshold is not None and risk_score > threshold

        if normalized.startswith("risk_below"):
            return threshold is not None and risk_score < threshold

        return False

    def evaluate_rules(
        self,
        rules: list[dict[str, Any]],
        classified_clauses: list[dict],
        clauses: list[str],
        risk_scores: dict[int, float],
    ) -> dict[int, list[str]]:
        if not rules:
            return {}

        violations: dict[int, list[str]] = {}

        for classified_clause in classified_clauses:
            idx = classified_clause["clause_index"]
            clause_type = classified_clause["clause_type"]
            clause_text = clauses[idx].lower()
            risk_score = float(risk_scores.get(idx, 0.0))

            for rule in rules:
                if rule.get("clause_type") != clause_type or not rule.get("is_active", True):
                    continue

                if self._matches_condition(
                    condition=rule.get("condition", ""),
                    clause_text=clause_text,
                    risk_score=risk_score,
                    threshold=rule.get("threshold"),
                ):
                    violations.setdefault(idx, []).append(
                        f"{rule.get('action', 'Review this clause')} "
                        f"(rule: {rule.get('condition', 'always')})"
                    )

        return violations

    def build_playbook_summary(
        self,
        personal_rules: list[dict[str, Any]],
        learned_suggestions: list[dict[str, Any]],
        personal_violations: dict[int, list[str]],
        classified_clauses: list[dict],
        community_benchmarks: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        impacted_clause_types = sorted(
            {
                classified_clause["clause_type"]
                for classified_clause in classified_clauses
                if classified_clause["clause_index"] in personal_violations
            }
        )

        high_signal_benchmarks = [
            {
                "clause_type": clause_type,
                "average_risk_score": benchmark.get("average_risk_score"),
            }
            for clause_type, benchmark in community_benchmarks.items()
            if benchmark.get("average_risk_score") is not None
        ]
        high_signal_benchmarks.sort(
            key=lambda item: item["average_risk_score"] if item["average_risk_score"] is not None else -1,
            reverse=True,
        )

        return {
            "active_rule_count": len(personal_rules),
            "matched_clause_count": len(personal_violations),
            "total_violations": sum(len(items) for items in personal_violations.values()),
            "clause_types_at_issue": impacted_clause_types,
            "learned_suggestions": learned_suggestions[:5],
            "community_benchmark_highlights": high_signal_benchmarks[:5],
        }

    def record_rejection(self, user_id: int, clause_type: str, db: Session):
        existing = (
            db.query(LearnedSuggestion)
            .filter(
                LearnedSuggestion.user_id == user_id,
                LearnedSuggestion.clause_type == clause_type,
            )
            .first()
        )
        if existing:
            existing.rejection_count += 1
            if existing.rejection_count >= 3 and not existing.is_accepted:
                existing.suggested_rule = (
                    f"Always review {clause_type} clauses before approving"
                )
        else:
            db.add(
                LearnedSuggestion(
                    user_id=user_id,
                    clause_type=clause_type,
                    rejection_count=1,
                )
            )
        db.commit()

    def refresh_community_benchmarks(self, db: Session):
        from sqlalchemy import func

        rows = (
            db.query(
                NegotiationOutcome.clause_type,
                func.avg(NegotiationOutcome.risk_score_diff).label("avg_diff"),
                func.count().label("cnt"),
            )
            .group_by(NegotiationOutcome.clause_type)
            .all()
        )

        for row in rows:
            existing = (
                db.query(CommunityBenchmark)
                .filter(CommunityBenchmark.clause_type == row.clause_type)
                .first()
            )
            average_risk_score = float(row.avg_diff) if row.avg_diff else 0.0
            if existing:
                existing.average_risk_score = average_risk_score
            else:
                db.add(
                    CommunityBenchmark(
                        clause_type=row.clause_type,
                        average_risk_score=average_risk_score,
                    )
                )
        db.commit()


playbook_service = PlaybookService()
