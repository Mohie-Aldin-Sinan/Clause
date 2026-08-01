import re

from app.core.constants import CLAUSE_TYPES


class FeatureExtractor:
    NUMBER_WORDS = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5,
        "six": 6,
        "seven": 7,
        "eight": 8,
        "nine": 9,
        "ten": 10,
        "eleven": 11,
        "twelve": 12,
        "thirteen": 13,
        "fourteen": 14,
        "fifteen": 15,
        "sixteen": 16,
        "seventeen": 17,
        "eighteen": 18,
        "nineteen": 19,
        "twenty": 20,
        "twenty-four": 24,
        "thirty": 30,
        "sixty": 60,
        "ninety": 90,
        "one hundred eighty": 180,
    }

    def extract(self, clause_text: str, clause_type: str) -> dict:
        text_lower = clause_text.lower()

        return {
            "clause_type_idx": CLAUSE_TYPES.index(clause_type) if clause_type in CLAUSE_TYPES else -1,
            "has_duration": self._has_duration(text_lower),
            "duration_months": self._extract_duration_months(text_lower),
            "has_liability_cap": self._has_liability_cap(text_lower),
            "is_uncapped_liability": self._is_uncapped(text_lower),
            "geographic_scope": self._get_geographic_scope(text_lower),
            "is_worldwide": int("worldwide" in text_lower or "global" in text_lower),
            "is_mutual": self._is_mutual(text_lower),
            "has_carve_outs": self._has_carve_outs(text_lower),
            "has_termination_right": self._has_termination_right(text_lower),
            "auto_renews": self._auto_renews(text_lower),
            "has_penalty": self._has_penalty(text_lower),
            "clause_length": len(clause_text),
            "has_shall": int("shall" in text_lower),
            "has_irrevocable": int("irrevocable" in text_lower),
            "has_perpetual": int("perpetual" in text_lower),
        }

    def _has_duration(self, text: str) -> int:
        patterns = [
            r"\d+\s*(year|month|day)",
            r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|sixty|ninety)\s+(year|month|day)s?\b",
            r"\b(one hundred eighty)\s+days?\b",
            r"for\s+\w+\s+year",
            r"perpetual",
            r"indefinite",
        ]
        return int(any(re.search(pattern, text) for pattern in patterns))

    def _extract_duration_months(self, text: str) -> float:
        year_match = re.search(r"(\d+)\s*year", text)
        if year_match:
            return float(year_match.group(1)) * 12

        word_year_match = re.search(
            r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)\s+years?\b",
            text,
        )
        if word_year_match:
            return float(self.NUMBER_WORDS[word_year_match.group(1)]) * 12

        month_match = re.search(r"(\d+)\s*month", text)
        if month_match:
            return float(month_match.group(1))

        word_month_match = re.search(
            r"\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|twenty-four)\s+months?\b",
            text,
        )
        if word_month_match:
            return float(self.NUMBER_WORDS[word_month_match.group(1)])

        day_match = re.search(r"(\d+)\s*day", text)
        if day_match:
            return float(day_match.group(1)) / 30.0

        word_day_match = re.search(r"\b(one hundred eighty|thirty|sixty|ninety)\s+days?\b", text)
        if word_day_match:
            return float(self.NUMBER_WORDS[word_day_match.group(1)]) / 30.0

        if "perpetual" in text or "indefinite" in text:
            return 9999.0
        return 0.0

    def _has_liability_cap(self, text: str) -> int:
        return int(
            bool(
                re.search(r"(cap|limit|maximum|not exceed).{0,50}(liability|damages)", text)
                or re.search(r"(liability|damages).{0,60}(cap|limit|maximum|not exceed)", text)
                or re.search(r"aggregate liability.{0,80}(fees paid|amounts paid|charges paid)", text)
                or re.search(r"(fees paid|amounts paid|charges paid).{0,80}(aggregate liability|liability)", text)
            )
        )

    def _is_uncapped(self, text: str) -> int:
        return int(bool(re.search(r"(unlimited|uncapped|no\s+limit).{0,30}(liability|damages)", text)))

    def _get_geographic_scope(self, text: str) -> int:
        if any(word in text for word in ["worldwide", "global", "international"]):
            return 3
        if any(word in text for word in ["national", "country", "india", "united states"]):
            return 2
        if any(word in text for word in ["state", "province", "city", "local"]):
            return 1
        return 0

    def _is_mutual(self, text: str) -> int:
        return int(bool(re.search(r"(mutual|both parties|each party)", text)))

    def _has_carve_outs(self, text: str) -> int:
        return int(bool(re.search(r"(except|excluding|provided that|notwithstanding)", text)))

    def _has_termination_right(self, text: str) -> int:
        return int(bool(re.search(r"(may terminate|right to terminate|upon termination)", text)))

    def _auto_renews(self, text: str) -> int:
        return int(bool(re.search(r"(auto.?renew|automatically renew|renew unless)", text)))

    def _has_penalty(self, text: str) -> int:
        return int(bool(re.search(r"(penalty|liquidated damages|fine)", text)))


feature_extractor = FeatureExtractor()
