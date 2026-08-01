import json
import logging
import os
import re
from pathlib import Path

import torch
from transformers import (
    AutoTokenizer,
    BertConfig,
    BertForSequenceClassification,
    DistilBertConfig,
    DistilBertForSequenceClassification,
)

from app.config import settings
from app.core.constants import CLAUSE_TYPES

logger = logging.getLogger(__name__)
HF_CACHE_DIR = Path(__file__).resolve().parents[2] / ".hf-cache"
HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HOME", str(HF_CACHE_DIR))
os.environ.setdefault("TRANSFORMERS_CACHE", str(HF_CACHE_DIR))
os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(HF_CACHE_DIR))


class ClauseClassifier:
    SIGNAL_PATTERNS = [
        ("Governing Law", [
            r"\bgoverning law\b",
            r"\bgoverned by\b.*\blaws? of\b",
            r"\bexclusive jurisdiction\b",
        ]),
        ("Termination For Convenience", [
            r"\btermination for convenience\b",
            r"\bterminate(?: this agreement)? for convenience\b",
            r"\beither party may terminate\b",
        ]),
        ("Renewal Term", [
            r"\bterm and renewal\b",
            r"\bautomatically renew\b",
            r"\bauto[- ]?renew",
            r"\bsuccessive one[- ]year terms?\b",
            r"\brenewal term\b",
        ]),
        ("Notice Period To Terminate Renewal", [
            r"\bdays? written notice before (?:the end of )?(?:the )?then-current term\b",
            r"\bnotice (?:to|for) terminate renewal\b",
        ]),
        ("Cap On Liability", [
            r"\bcap on liability\b",
            r"\baggregate liability\b.*\bnot exceed\b",
            r"\baggregate liability\b.*\bexceed\b.*\bfees paid\b",
            r"\bmaximum liability\b",
            r"\bliability\b.*\bcapped at\b",
            r"\bfees paid in the prior (?:twelve|12) months\b",
            r"\bfees paid\b.*\b(?:twelve|12)\s+months\b",
            r"\bfees paid\b.*\bpreceding the claim\b",
            r"\btotal liability\b.*\bshall not exceed\b",
        ]),
        ("Uncapped Liability", [
            r"\buncapped liability\b",
            r"\bunlimited liability\b",
            r"\bwithout limitation\b.*\bliability\b",
            r"\bno cap on liability\b",
        ]),
        ("Limitation Of Liability", [
            r"\blimitation of liability\b",
            r"\bin no event shall\b.*\bliable\b",
            r"\bindirect\s+incidental\s+special\s+punitive\s+or\s+consequential\s+damages\b",
            r"\bconsequential damages\b",
            r"\blost profits\b",
        ]),
        ("Exclusivity", [
            r"\bexclusive (?:provider|supplier|partner|reseller|distributor)\b",
            r"\bexclusively from provider\b",
            r"\bexclusively from\b",
            r"\bshall not engage any other\b",
            r"\bshall not engage any alternate vendor\b",
            r"\bsole and exclusive\b.*\b(?:rights?|provider|supplier)\b",
            r"\bexclusivity\b",
        ]),
        ("Non-Compete", [
            r"\bnon[- ]compete\b",
            r"\bshall not compete\b",
            r"\bengage in any competing business\b",
            r"\bcompeting products? or services\b",
        ]),
        ("Most Favored Nation", [
            r"\bmost favored nation\b",
            r"\bmfn\b",
            r"\bterms no less favorable\b",
            r"\bno less favorable than\b",
        ]),
        ("Anti-Assignment", [
            r"\banti-assignment\b",
            r"\bmay assign this agreement\b",
            r"\bassign this agreement\b",
            r"\battempted assignment\b",
        ]),
        ("Change Of Control", [
            r"\bchange of control\b",
            r"\bmerger, acquisition, or sale of substantially all assets\b",
            r"\bsale of substantially all assets\b",
        ]),
        ("Audit Rights", [
            r"\baudit rights?\b",
            r"\bright to audit\b",
            r"\baudit\b.*\bbooks and records\b",
        ]),
        ("Insurance", [
            r"\binsurance\b",
            r"\bcoverage\b",
            r"\bcertificate of insurance\b",
            r"\bcommercial general liability\b",
            r"\berrors? and omissions\b",
            r"\bcyber liability\b",
        ]),
        ("Warranty Duration", [
            r"\bwarranty duration\b",
            r"\bwarranty period\b",
            r"\bfor a period of\b.*\bwarrant",
        ]),
        ("IP Ownership Assignment", [
            r"\bhereby assigns\b.*\ball right, title and interest\b",
            r"\bip ownership assignment\b",
            r"\bownership of intellectual property\b",
        ]),
        ("License Grant", [
            r"\blicense grant\b",
            r"\bgrants? .* license\b",
            r"\bnon-exclusive license\b",
            r"\bright to access and use\b",
            r"\blicensed materials\b",
        ]),
        ("Affiliate License-Licensor", [
            r"\blicensor and its affiliates\b",
            r"\baffiliates of licensor\b",
            r"\bgranted by licensor or any of its affiliates\b",
        ]),
        ("Affiliate License-Licensee", [
            r"\blicensee and its affiliates\b",
            r"\bcustomer and its affiliates\b",
            r"\buse by licensee affiliates\b",
            r"\baccess by customer affiliates\b",
            r"\bcontrolled affiliates may access and use\b",
            r"\baffiliates may access and use the service\b",
        ]),
        ("Non-Transferable License", [
            r"\bnon-transferable license\b",
            r"\bnon[- ]transferable\b.*\blicense\b",
            r"\bpersonal, non[- ]transferable\b",
            r"\bnon[- ]sublicensable and non[- ]transferable\b",
        ]),
        ("Irrevocability Or Perpetual License", [
            r"\birrevocable\b.*\blicense\b",
            r"\bperpetual\b.*\blicense\b",
        ]),
        ("Minimum Commitment", [
            r"\bminimum commitment\b",
            r"\bminimum purchase\b",
        ]),
        ("Volume Restriction", [
            r"\bvolume restriction\b",
            r"\bmaximum volume\b",
        ]),
        ("Revenue-Based Payment", [
            r"\brevenue[- ]based payment\b",
            r"\bpercentage of revenue\b",
            r"\broyalty\b",
        ]),
        ("Third Party Beneficiary", [
            r"\bthird party beneficiar(?:y|ies)\b",
            r"\bno third party shall have any rights\b",
            r"\bintended beneficiary\b",
        ]),
        ("Preamble / Parties", [
            r"\bservice agreement\b",
            r"\bis entered into between\b",
            r"\bbetween\b.*\bprovider\b.*\bcustomer\b",
        ]),
        ("Services / Scope", [
            r"\bservices\b",
            r"\bprovider shall provide\b",
            r"\bscope of services\b",
        ]),
        ("Fees / Payment", [
            r"\bfees\b",
            r"\binvoice receipt\b",
            r"\blate payments may accrue interest\b",
            r"\bgst\b",
            r"\bpayment terms\b",
        ]),
        ("Confidentiality", [
            r"\bconfidentiality\b",
            r"\bconfidential information\b",
            r"\bstrictly confidential\b",
        ]),
        ("Notices", [
            r"\bnotices\b",
            r"\bdelivered by email\b",
            r"\brecognized courier\b",
        ]),
        ("Data Protection", [
            r"\bpersonal data\b",
            r"\bdata protection\b",
            r"\bdata breach\b",
            r"\bdigital personal data protection\b",
            r"\bsubprocessors?\b",
        ]),
        ("Support / SLA", [
            r"\buptime\b",
            r"\bservice credits?\b",
            r"\bsupport tickets?\b",
            r"\bseverity incidents?\b",
            r"\bsla\b",
        ]),
        ("Acceptance Criteria", [
            r"\bacceptance criteria\b",
            r"\buser acceptance\b",
            r"\bdeliverables? will be deemed accepted\b",
            r"\bconform(?:ity|ing)\b",
        ]),
    ]
    PRIMARY_SIGNAL_PRIORITY = [
        "Termination For Convenience",
        "Cap On Liability",
        "Uncapped Liability",
        "Limitation Of Liability",
        "Exclusivity",
        "Non-Compete",
        "Most Favored Nation",
        "Governing Law",
        "Anti-Assignment",
        "Change Of Control",
        "Renewal Term",
        "Notice Period To Terminate Renewal",
        "Audit Rights",
        "Insurance",
        "Warranty Duration",
        "IP Ownership Assignment",
        "Affiliate License-Licensee",
        "Affiliate License-Licensor",
        "Non-Transferable License",
        "Irrevocability Or Perpetual License",
        "License Grant",
        "Third Party Beneficiary",
        "Minimum Commitment",
        "Volume Restriction",
        "Revenue-Based Payment",
        "Data Protection",
        "Support / SLA",
        "Acceptance Criteria",
        "Confidentiality",
        "Fees / Payment",
        "Services / Scope",
        "Notices",
        "Preamble / Parties",
    ]
    WEAK_LABEL_FOCUS = {
        "Cap On Liability",
        "Exclusivity",
        "Non-Compete",
        "Most Favored Nation",
        "Insurance",
        "License Grant",
        "Affiliate License-Licensee",
        "Affiliate License-Licensor",
        "Non-Transferable License",
        "Third Party Beneficiary",
    }

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = None
        self.model = None
        self.loaded = False
        self.class_names = CLAUSE_TYPES

        checkpoint_path = self._resolve_checkpoint_path()
        tokenizer_path = self._resolve_tokenizer_path()
        label_paths = self._resolve_label_map_paths()

        if checkpoint_path and tokenizer_path:
            self._load_trained_artifacts(checkpoint_path, tokenizer_path, label_paths)
        else:
            logger.warning("Trained classifier artifacts not found. Falling back to heuristic mode.")

    def _resolve_checkpoint_path(self) -> Path | None:
        candidates = [
            Path.home() / "Downloads" / "best_clause_classifier_contracts_bert.pt",
            Path(__file__).resolve().parent / "models" / "best_clause_classifier_contracts_bert.pt",
            settings.CLAUSE_CLASSIFIER_CHECKPOINT_PATH,
            Path.home() / "Downloads" / "best_clause_classifier_v2.pt",
            Path.home() / "Downloads" / "best_clause_classifier.pt",
            Path(__file__).resolve().parent / "models" / "best_clause_classifier_v2.pt",
            Path(__file__).resolve().parent / "models" / "best_clause_classifier.pt",
        ]
        for candidate in candidates:
            if not candidate:
                continue
            candidate_path = Path(candidate)
            if candidate_path.exists():
                return candidate_path
        return None

    def _resolve_tokenizer_path(self) -> Path | None:
        candidates = [
            Path(__file__).resolve().parent / "models" / "clause_tokenizer_contracts_bert",
            Path.home() / "Downloads" / "clause_tokenizer_contracts_bert",
            settings.CLAUSE_CLASSIFIER_TOKENIZER_PATH,
            Path.home() / "Downloads" / "clause_tokenizer_v2",
            Path.home() / "Downloads" / "clause_tokenizer",
            Path(__file__).resolve().parent / "models" / "clause_tokenizer_v2",
            Path(__file__).resolve().parent / "models" / "clause_tokenizer",
        ]
        for candidate in candidates:
            if not candidate:
                continue
            candidate_path = Path(candidate)
            resolved = self._normalize_tokenizer_dir(candidate_path)
            if resolved is not None:
                return resolved
        return None

    def _normalize_tokenizer_dir(self, path: Path) -> Path | None:
        if not path.exists():
            return None
        if (path / "tokenizer_config.json").exists():
            return path
        children = [child for child in path.iterdir() if child.is_dir()]
        for child in children:
            if (child / "tokenizer_config.json").exists():
                return child
        return None

    def _resolve_label_map_paths(self) -> tuple[Path | None, Path | None]:
        base_dir = Path(__file__).resolve().parent / "models"
        label_candidates = [
            (base_dir / "label_to_id_contracts_bert.json", base_dir / "id_to_label_contracts_bert.json"),
            (base_dir / "label_to_id_v2.json", base_dir / "id_to_label_v2.json"),
            (base_dir / "label_to_id.json", base_dir / "id_to_label.json"),
        ]
        for label_to_id_path, id_to_label_path in label_candidates:
            if label_to_id_path.exists() and id_to_label_path.exists():
                return label_to_id_path, id_to_label_path
        return None, None

    def _load_label_maps(self, label_to_id_path: Path | None, id_to_label_path: Path | None):
        if not label_to_id_path or not id_to_label_path:
            return
        label_to_id = json.loads(label_to_id_path.read_text(encoding="utf-8"))
        id_to_label_raw = json.loads(id_to_label_path.read_text(encoding="utf-8"))
        id_to_label = {int(key): value for key, value in id_to_label_raw.items()}
        ordered = [id_to_label[index] for index in sorted(id_to_label.keys())]
        if set(ordered) == set(label_to_id.keys()):
            self.class_names = ordered

    def _load_trained_artifacts(
        self,
        checkpoint_path: Path,
        tokenizer_path: Path,
        label_paths: tuple[Path | None, Path | None],
    ) -> None:
        try:
            self._load_label_maps(*label_paths)
            self.tokenizer = AutoTokenizer.from_pretrained(
                str(tokenizer_path),
                local_files_only=True,
            )
            checkpoint = torch.load(str(checkpoint_path), map_location="cpu", weights_only=False)
            state_dict = checkpoint.get("model_state_dict", checkpoint)
            self.model = self._build_model_for_state_dict(state_dict)
            missing_keys, unexpected_keys = self.model.load_state_dict(state_dict, strict=False)
            if missing_keys:
                logger.warning("Classifier load missing keys: %s", missing_keys)
            if unexpected_keys:
                logger.warning("Classifier load unexpected keys: %s", unexpected_keys)

            self.model.to(self.device)
            self.model.eval()
            self.loaded = True
            logger.info("Clause classifier ready with %s labels", len(self.class_names))
        except Exception as exc:
            logger.exception("Failed to load trained clause classifier: %s", exc)
            self.tokenizer = None
            self.model = None
            self.loaded = False

    def _build_model_for_state_dict(self, state_dict: dict):
        label2id = {label: idx for idx, label in enumerate(self.class_names)}
        id2label = {idx: label for idx, label in enumerate(self.class_names)}
        state_keys = list(state_dict.keys())

        if any(key.startswith("bert.") for key in state_keys):
            config = BertConfig(
                num_labels=len(self.class_names),
                id2label=id2label,
                label2id=label2id,
            )
            return BertForSequenceClassification(config)

        config = DistilBertConfig(
            num_labels=len(self.class_names),
            id2label=id2label,
            label2id=label2id,
        )
        return DistilBertForSequenceClassification(config)

    def classify(self, text: str) -> dict:
        signal_meta = self._detect_signals(text)
        detected_signals = signal_meta["labels"]
        if detected_signals and signal_meta["should_override"]:
            return self._build_signal_response(signal_meta)

        if not self.loaded:
            return self._heuristic_classify(text)

        with torch.inference_mode():
            inputs = self.tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True,
            )
            inputs.pop("token_type_ids", None)
            inputs = {key: value.to(self.device) for key, value in inputs.items()}
            outputs = self.model(**inputs)
            probabilities = torch.softmax(outputs.logits, dim=-1)[0].detach().cpu().tolist()

        label_scores = {label: float(score) for label, score in zip(self.class_names, probabilities)}
        ranked = sorted(label_scores.items(), key=lambda item: item[1], reverse=True)
        top_label, top_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else 0.0
        confidence_gap = round(top_score - second_score, 4)
        confidence_band = self._confidence_band(top_score, confidence_gap)

        if detected_signals:
            primary_signal = signal_meta["primary"]
            signal_score = signal_meta["score"]
            if (
                primary_signal != top_label
                and (
                    signal_meta["heading_match"]
                    or signal_score >= 4
                    or (
                        primary_signal in self.WEAK_LABEL_FOCUS
                        and (top_score < 0.8 or confidence_gap < 0.15)
                    )
                )
            ):
                return self._build_signal_response(signal_meta)

        return {
            "primary_category": top_label,
            "probabilities": label_scores,
            "top_score": round(top_score, 4),
            "confidence_gap": confidence_gap,
            "confidence_band": confidence_band,
            "inference_source": "ml_model",
            "detected_signals": [],
            "top_predictions": [{"label": label, "score": round(score, 4)} for label, score in ranked[:3]],
        }

    def _heuristic_classify(self, text: str) -> dict:
        signal_meta = self._detect_signals(text)
        if signal_meta["labels"]:
            return self._build_signal_response(signal_meta, loaded_model=False)

        label = "Document Name" if "Document Name" in self.class_names else self.class_names[0]
        probabilities = {clause_type: 0.01 for clause_type in self.class_names}
        probabilities[label] = 0.76
        return {
            "primary_category": label,
            "probabilities": probabilities,
            "top_score": 0.76,
            "confidence_gap": 0.65,
            "confidence_band": "MEDIUM",
            "inference_source": "heuristic_fallback",
            "detected_signals": [],
            "top_predictions": [{"label": label, "score": 0.76}],
        }

    def _detect_signals(self, text: str) -> dict:
        cleaned_text = self._normalize_text(text)
        heading_window = cleaned_text[:160]
        score_map = {}
        heading_hits = set()
        pattern_hits = {}

        for label, patterns in self.SIGNAL_PATTERNS:
            normalized_label = self._normalize_text(label)
            if heading_window.startswith(normalized_label):
                score_map[label] = score_map.get(label, 0) + 4
                heading_hits.add(label)

            hit_count = 0
            for pattern in patterns:
                if re.search(pattern, cleaned_text):
                    hit_count += 1
            if hit_count:
                score_map[label] = score_map.get(label, 0) + hit_count
                pattern_hits[label] = hit_count

        score_map = self._apply_signal_refinements(cleaned_text, score_map)

        ordered_labels = sorted(
            score_map.keys(),
            key=lambda label: (score_map[label], -self.PRIMARY_SIGNAL_PRIORITY.index(label) if label in self.PRIMARY_SIGNAL_PRIORITY else 0),
            reverse=True,
        )
        if not ordered_labels:
            return {
                "labels": [],
                "scores": {},
                "primary": None,
                "score": 0,
                "heading_match": False,
                "should_override": False,
            }

        primary_label = self._pick_primary_signal(ordered_labels)
        primary_score = score_map.get(primary_label, 0)
        should_override = primary_label in heading_hits or primary_score >= 3
        return {
            "labels": ordered_labels,
            "scores": score_map,
            "primary": primary_label,
            "score": primary_score,
            "heading_match": primary_label in heading_hits,
            "pattern_hits": pattern_hits,
            "should_override": should_override,
        }

    def _apply_signal_refinements(self, cleaned_text: str, score_map: dict[str, int]) -> dict[str, int]:
        refined = dict(score_map)
        has_fee_based_cap = any(
            phrase in cleaned_text
            for phrase in [
                "aggregate liability exceed the fees paid",
                "aggregate liability shall not exceed the fees paid",
                "fees paid by customer",
                "preceding the claim",
            ]
        )

        if "Exclusivity" in refined and "exclusive jurisdiction" in cleaned_text:
            refined["Exclusivity"] = max(refined["Exclusivity"] - 2, 0)

        if "Cap On Liability" in refined and "Limitation Of Liability" not in refined:
            refined["Limitation Of Liability"] = 1
        if has_fee_based_cap:
            refined["Cap On Liability"] = max(refined.get("Cap On Liability", 0), 4)
            if "uncapped" not in cleaned_text and "unlimited liability" not in cleaned_text and "no cap on liability" not in cleaned_text:
                refined["Uncapped Liability"] = 0
        if "License Grant" in refined and "Non-Transferable License" in refined:
            refined["Non-Transferable License"] += 1
        if "License Grant" in refined and "Affiliate License-Licensee" in refined:
            refined["Affiliate License-Licensee"] += 1
        if "License Grant" in refined and "Affiliate License-Licensor" in refined:
            refined["Affiliate License-Licensor"] += 1
        if "Change Of Control" in refined and "assign" in cleaned_text:
            refined["Anti-Assignment"] = max(refined.get("Anti-Assignment", 0), 1)
        if "Third Party Beneficiary" in refined and "no third party" in cleaned_text:
            refined["Third Party Beneficiary"] += 1
        if "Most Favored Nation" in refined and "favorable" in cleaned_text:
            refined["Most Favored Nation"] += 1
        if "Insurance" in refined and "coverage" in cleaned_text and "liability" in cleaned_text:
            refined["Insurance"] += 1

        return {label: score for label, score in refined.items() if score > 0}

    def _build_signal_response(self, signal_meta: dict, loaded_model: bool = True) -> dict:
        detected_signals = signal_meta["labels"]
        primary_label = signal_meta["primary"] or self._pick_primary_signal(detected_signals)
        probabilities = {clause_type: 0.01 for clause_type in self.class_names}
        primary_score = signal_meta.get("score", 0)
        top_probability = 0.99 if signal_meta.get("heading_match") else 0.94 if primary_score >= 4 else 0.88
        probabilities[primary_label] = top_probability

        secondary_predictions = []
        secondary_labels = [signal for signal in detected_signals if signal != primary_label][:2]
        for index, signal in enumerate(secondary_labels, start=1):
            score = round(max(top_probability - 0.12 - (index * 0.08), 0.52), 4)
            probabilities[signal] = score
            secondary_predictions.append({"label": signal, "score": score})

        inference_source = "hybrid_rule_override" if loaded_model and self.loaded else "heuristic_override"
        return {
            "primary_category": primary_label,
            "probabilities": probabilities,
            "top_score": round(top_probability, 4),
            "confidence_gap": round(max(top_probability - (secondary_predictions[0]["score"] if secondary_predictions else 0.62), 0.14), 4),
            "confidence_band": "HIGH" if top_probability >= 0.94 else "MEDIUM",
            "inference_source": inference_source,
            "detected_signals": detected_signals,
            "top_predictions": [{"label": primary_label, "score": round(top_probability, 4)}, *secondary_predictions],
        }

    def _pick_primary_signal(self, detected_signals: list[str]) -> str:
        for label in self.PRIMARY_SIGNAL_PRIORITY:
            if label in detected_signals:
                return label
        return detected_signals[0]

    def _normalize_text(self, text: str) -> str:
        normalized = re.sub(r"[^a-z0-9\s]", " ", text.lower())
        return re.sub(r"\s+", " ", normalized).strip()

    def _confidence_band(self, top_score: float, confidence_gap: float) -> str:
        if top_score >= 0.85 and confidence_gap >= 0.2:
            return "HIGH"
        if top_score >= 0.65 and confidence_gap >= 0.08:
            return "MEDIUM"
        return "LOW"


classifier = ClauseClassifier()
