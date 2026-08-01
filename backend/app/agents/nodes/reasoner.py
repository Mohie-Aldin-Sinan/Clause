from app.agents.state import ContractState
import logging
from app.config import settings
from openai import OpenAI
import json
import httpx
import re

logger = logging.getLogger(__name__)


_PROPER_NOUN_STOPWORDS = {
    "This", "That", "The", "And", "For", "Not", "Any", "Use", "Make", "Allow",
    "Customer", "Provider", "Company", "Parties", "Party", "Receiving", "Disclosing",
    "Agreement", "Services", "Term", "Law", "Notice", "Notices", "Liability",
    "Confidential", "Information", "Affiliate", "Affiliates", "Sublicensees",
}


def _normalize_text(value: str) -> str:
    return " ".join((value or "").split())


def _generic_rewrite_template(clause_type: str, clause_text: str) -> str:
    text_lower = clause_text.lower()

    templates = {
        "Governing Law": "This Agreement will be governed by the laws of India, and the courts at Bengaluru, Karnataka will have exclusive jurisdiction.",
        "Termination For Convenience": "Either party may terminate this Agreement for convenience on not less than thirty (30) days' prior written notice to the other party.",
        "Renewal Term": "The Agreement will renew only for successive short renewal terms unless either party gives written notice of non-renewal at least thirty (30) days before the then-current term ends.",
        "Cap On Liability": "Except for fraud, willful misconduct, or unpaid fees, each party's aggregate liability under this Agreement will not exceed the fees paid or payable under this Agreement during the twelve (12) months preceding the claim.",
        "Limitation Of Liability": "Neither party will be liable to the other for any indirect, incidental, special, consequential, or punitive damages arising out of this Agreement, except to the extent caused by fraud or willful misconduct.",
        "Anti-Assignment": "Neither party may assign this Agreement without the other party's prior written consent, except to an affiliate or in connection with a merger, acquisition, or sale of substantially all assets upon written notice.",
        "Change Of Control": "A change of control of either party will not by itself terminate this Agreement, and assignment in connection with a bona fide merger, acquisition, or sale of substantially all assets will be permitted on written notice.",
        "Preamble / Parties": "This Agreement is entered into between the correctly named legal entities listed below, and each party's address and notice details must be accurate before signature.",
        "Services / Scope": "Provider will perform only the services expressly described in the applicable order form or statement of work, together with the acceptance criteria, milestones, and change-control process stated there.",
        "Fees / Payment": "Customer will pay undisputed invoices within thirty (30) days of receipt, and Provider may suspend the affected services only after prior written notice and a reasonable cure period for non-payment.",
        "Confidentiality": "Each party will use the other party's confidential information only to perform this Agreement, will protect it with reasonable care, and may disclose it only to personnel and advisers with a need to know and equivalent confidentiality obligations.",
        "Notices": "Formal notices under this Agreement must be sent to the designated email and notice address of the receiving party, and email notice will be effective when confirmed by ordinary course delivery records.",
        "Exclusivity": "Any exclusivity under this Agreement will be limited to the specific services, customers, or territory expressly listed in the applicable order form, will last no longer than six (6) months, and will terminate automatically unless renewed in writing by both parties.",
        "Non-Compete": "Any non-compete restriction will be limited to the specific competing activity necessary to protect the disclosing party's legitimate interests, for a short defined period, and only in the expressly stated territory.",
        "Most Favored Nation": "If a most-favored-nation obligation applies, it will be limited to substantially similar services sold to similarly situated customers during the stated period and will exclude bundled deals, strategic discounts, and one-off settlement arrangements.",
        "License Grant": "Provider grants Customer a non-exclusive, non-transferable, revocable license during the term to use the deliverables solely for Customer's internal business purposes in accordance with this Agreement.",
        "Non-Transferable License": "The license granted under this Agreement is non-transferable except to a permitted affiliate or successor in connection with an allowed assignment of this Agreement.",
        "Audit Rights": "Any audit right will be exercised on reasonable prior notice, during normal business hours, no more than once in any twelve (12) month period, and subject to confidentiality protections.",
        "Insurance": "Provider will maintain commercially reasonable insurance coverage customary for its business and will furnish certificates of insurance on written request.",
        "Third Party Beneficiary": "This Agreement is for the sole benefit of the parties and their permitted successors and assigns, and no other person will be a third-party beneficiary of this Agreement.",
        "No-Solicit Of Customers": "Neither party will knowingly solicit the other party's existing customers identified through this engagement for competing services during the term and for a short defined period thereafter.",
        "No-Solicit Of Employees": "Neither party will directly solicit for employment the employees of the other party who were materially involved in this engagement during the term and for twelve (12) months thereafter, excluding general solicitations not targeted at those employees.",
        "Non-Disparagement": "Neither party will knowingly make false or misleading public statements that materially disparage the other party or its business.",
        "Acceptance Criteria": "Deliverables will be deemed accepted only if they satisfy the objective acceptance criteria set out in the applicable statement of work or order form after a reasonable review period.",
        "Support / SLA": "Provider will provide the support services and service levels expressly stated in the applicable order form, including response times, escalation paths, and service credits where agreed.",
        "Data Protection": "Each party will comply with applicable data protection laws, process personal data only for the agreed purposes, and implement reasonable technical and organizational security measures.",
        "Warranty Duration": "Provider's performance warranty will apply for thirty (30) days after delivery or acceptance of the relevant deliverable unless a different period is expressly stated in the order form.",
    }

    if clause_type in templates:
        return templates[clause_type]

    if "mutual" in text_lower:
        return "Keep the clause mutual, narrow the obligation to what is commercially necessary, and add clear limits, carve-outs, and notice mechanics."

    return "Tighten the clause to the minimum commercially necessary scope, make the obligations mutual where possible, and add clear limits, carve-outs, and notice mechanics."


def _has_foreign_proper_nouns(suggested_language: str, clause_text: str) -> bool:
    suggestion_tokens = {
        token for token in re.findall(r"\b[A-Z][A-Za-z0-9&.-]{2,}\b", suggested_language or "")
        if token not in _PROPER_NOUN_STOPWORDS
    }
    if not suggestion_tokens:
        return False

    source_tokens = {
        token for token in re.findall(r"\b[A-Z][A-Za-z0-9&.-]{2,}\b", clause_text or "")
        if token not in _PROPER_NOUN_STOPWORDS
    }
    foreign_tokens = suggestion_tokens - source_tokens
    return len(foreign_tokens) >= 2


def _sanitize_suggested_language(
    suggested_language: str,
    clause_type: str,
    clause_text: str,
    benchmark: str,
) -> str:
    normalized_suggestion = _normalize_text(suggested_language)
    normalized_clause = _normalize_text(clause_text)
    normalized_benchmark = _normalize_text(benchmark)

    if not normalized_suggestion:
        return _generic_rewrite_template(clause_type, clause_text)

    if normalized_suggestion == normalized_clause:
        return "No safer rewrite suggested because the source language is already materially aligned."

    if normalized_benchmark and normalized_suggestion == normalized_benchmark:
        return _generic_rewrite_template(clause_type, clause_text)

    if _has_foreign_proper_nouns(normalized_suggestion, normalized_clause):
        return _generic_rewrite_template(clause_type, clause_text)

    return normalized_suggestion


def _offline_reasoning_bundle(clause_type: str, clause_text: str, risk: float, benchmark: str) -> dict:
    text_lower = clause_text.lower()

    templates = {
        "Governing Law": {
            "explanation": "This clause decides which jurisdiction's law governs the contract and where disputes are likely to be fought.",
            "worst_case_scenario": "A founder may be forced to handle disputes in an expensive or inconvenient forum.",
            "suggested_language": _generic_rewrite_template("Governing Law", clause_text),
        },
        "Termination For Convenience": {
            "explanation": "This clause controls whether a party can walk away without cause and how much notice is required.",
            "worst_case_scenario": "The other side can terminate early, disrupting revenue or operations while keeping you locked in longer.",
            "suggested_language": _generic_rewrite_template("Termination For Convenience", clause_text),
        },
        "Renewal Term": {
            "explanation": "This clause sets the initial term and whether the agreement renews automatically.",
            "worst_case_scenario": "The company gets trapped into another long term because the opt-out window is too narrow or easy to miss.",
            "suggested_language": _generic_rewrite_template("Renewal Term", clause_text),
        },
        "Cap On Liability": {
            "explanation": "This clause limits the maximum financial exposure under the agreement.",
            "worst_case_scenario": "If the cap is one-sided or missing carve-outs, the founder can face disproportionate downside in a dispute.",
            "suggested_language": _generic_rewrite_template("Cap On Liability", clause_text),
        },
        "Limitation Of Liability": {
            "explanation": "This clause excludes categories of damages such as indirect, special, or consequential losses.",
            "worst_case_scenario": "A one-sided limitation can strip the founder of practical remedies while preserving the counterparty's leverage.",
            "suggested_language": _generic_rewrite_template("Limitation Of Liability", clause_text),
        },
        "Anti-Assignment": {
            "explanation": "This clause governs whether the agreement can be transferred to an affiliate, buyer, or successor.",
            "worst_case_scenario": "A rigid restriction can block financing, restructuring, or an acquisition unless the counterparty consents.",
            "suggested_language": _generic_rewrite_template("Anti-Assignment", clause_text),
        },
        "Change Of Control": {
            "explanation": "This clause affects what happens if one party is acquired or undergoes a control change.",
            "worst_case_scenario": "The contract can terminate or become consent-bound right when the company is raising capital or exiting.",
            "suggested_language": _generic_rewrite_template("Change Of Control", clause_text),
        },
        "Preamble / Parties": {
            "explanation": "This opening language identifies the parties and frames the agreement, so names and defined roles need to be accurate.",
            "worst_case_scenario": "If the parties or agreement description are wrong, the contract can become harder to enforce or interpret.",
            "suggested_language": _generic_rewrite_template("Preamble / Parties", clause_text),
        },
        "Services / Scope": {
            "explanation": "This clause describes what work the provider is actually obligated to deliver.",
            "worst_case_scenario": "A vague scope can create open-ended delivery expectations, disputes over change requests, and payment friction.",
            "suggested_language": _generic_rewrite_template("Services / Scope", clause_text),
        },
        "Fees / Payment": {
            "explanation": "This clause controls how and when money is paid, and whether late-payment consequences are reasonable.",
            "worst_case_scenario": "Weak payment language can delay cash collection or create disputes around invoices and suspension rights.",
            "suggested_language": _generic_rewrite_template("Fees / Payment", clause_text),
        },
        "Confidentiality": {
            "explanation": "This clause governs how confidential information can be used, disclosed, and protected.",
            "worst_case_scenario": "If the obligations are one-sided or too vague, sensitive information can be exposed without clear remedies.",
            "suggested_language": _generic_rewrite_template("Confidentiality", clause_text),
        },
        "Notices": {
            "explanation": "This clause sets the valid channels for formal legal notices under the contract.",
            "worst_case_scenario": "A bad notice clause can cause missed deadlines, ineffective termination notices, or disputes about whether a notice was delivered.",
            "suggested_language": _generic_rewrite_template("Notices", clause_text),
        },
    }

    base = templates.get(
        clause_type,
        {
            "explanation": f"This clause is categorized as {clause_type} and should be reviewed for balance, mutuality, and operational burden.",
            "worst_case_scenario": "If accepted without negotiation, the clause could impose broader obligations or fewer remedies than the founder expects.",
            "suggested_language": _generic_rewrite_template(clause_type, clause_text),
        },
    )

    if risk >= 0.65:
        severity_note = " The current wording looks high-risk and should be negotiated before signature."
    elif risk >= 0.35:
        severity_note = " The wording is workable but should be tightened before signing."
    else:
        severity_note = " The wording is relatively balanced, but the founder should still confirm scope and carve-outs."

    explanation = base["explanation"] + severity_note
    if "mutual" in text_lower and risk < 0.4:
        explanation += " Mutual language is a positive signal."

    if risk >= 0.65:
        negotiation_priority = "Immediate"
        founder_action = "Push back on this clause before signature and propose replacement language."
    elif risk >= 0.35:
        negotiation_priority = "Important"
        founder_action = "Negotiate tighter wording and make the obligations more balanced."
    else:
        negotiation_priority = "Review"
        founder_action = "Confirm the commercial intent and keep the language under watch during negotiation."

    return {
        "explanation": explanation,
        "worst_case_scenario": base["worst_case_scenario"],
        "suggested_language": _sanitize_suggested_language(
            base["suggested_language"],
            clause_type,
            clause_text,
            benchmark,
        ),
        "negotiation_priority": negotiation_priority,
        "founder_action": founder_action,
    }


def _reasoning_provider() -> str:
    provider = (settings.REASONING_PROVIDER or "offline").strip().lower()
    if provider == "openai" and settings.OPENAI_API_KEY:
        return "openai"
    if provider == "ollama":
        return "ollama"
    if settings.OPENAI_API_KEY and provider == "auto":
        return "openai"
    if provider == "auto":
        return "offline"
    return "offline"


def _ollama_reasoning_bundle(clause_type: str, clause_text: str, risk: float, benchmark: str) -> dict | None:
    prompt = (
        "You are an expert contract lawyer advising an Indian startup founder. "
        "Return strict JSON with keys explanation, worst_case_scenario, suggested_language, negotiation_priority, founder_action. "
        "Use the market benchmark only as guidance. Do not copy it verbatim. Keep party names grounded in the clause text and keep suggested_language practical and concise.\n\n"
        f"Clause Type: {clause_type}\n"
        f"Risk Score: {risk:.2f}\n"
        f"Market Benchmark: {benchmark or 'None'}\n"
        f"Clause Text:\n{clause_text}"
    )

    try:
        response = httpx.post(
            f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate",
            json={
                "model": settings.OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "format": "json",
            },
            timeout=45.0,
        )
        response.raise_for_status()
        payload = response.json()
        content = payload.get("response", "{}")
        parsed = json.loads(content)
        return {
            "explanation": parsed.get("explanation", ""),
            "worst_case_scenario": parsed.get("worst_case_scenario", ""),
            "suggested_language": _sanitize_suggested_language(
                parsed.get("suggested_language", ""),
                clause_type,
                clause_text,
                benchmark,
            ),
            "negotiation_priority": parsed.get("negotiation_priority", ""),
            "founder_action": parsed.get("founder_action", ""),
        }
    except Exception as exc:
        logger.warning("Ollama reasoning unavailable, falling back to deterministic reasoning. %s", exc)
        return None

def reasoning_node(state: ContractState) -> ContractState:
    """
    Node 5: Reasoning
    Uses GPT-4o-mini to generate plain-language explanation, worst-case scenario, and safer language.
    """
    logger.info("LangGraph Node 5: Reasoning")
    
    clauses = state.get("clauses", [])
    classified = state.get("classified_clauses", [])
    comparisons = state.get("comparisons", {})
    risk_scores = state.get("risk_scores", {})
    
    reasoning_results = {}

    provider = _reasoning_provider()

    if provider == "offline":
        logger.warning("Using deterministic offline reasoning.")
        for c in classified:
            idx = c["clause_index"]
            c_type = c["clause_type"]
            risk = risk_scores.get(idx, 0.0)
            benchmark = comparisons.get(idx, "No benchmark available.")
            reasoning_results[idx] = _offline_reasoning_bundle(
                clause_type=c_type,
                clause_text=clauses[idx] if idx < len(clauses) else "",
                risk=risk,
                benchmark=benchmark,
            )
        return {"reasoning": reasoning_results}

    client = OpenAI(api_key=settings.OPENAI_API_KEY) if provider == "openai" else None

    for c in classified:
        idx = c["clause_index"]
        c_type = c["clause_type"]
        text = clauses[idx]
        benchmark = comparisons.get(idx, "")
        risk = risk_scores.get(idx, 0.0)

        if provider == "ollama":
            result = _ollama_reasoning_bundle(c_type, text, risk, benchmark)
            if result is not None:
                reasoning_results[idx] = result
                continue

        try:
            response = client.responses.create(
                model="gpt-4o-mini",
                temperature=0,
                input=[
                    {
                        "role": "system",
                        "content": (
                            "You are an expert contract lawyer advising an Indian startup founder. "
                            "Return strict JSON with keys: explanation, worst_case_scenario, suggested_language, negotiation_priority, founder_action. "
                            "Use the market benchmark only as guidance, never as verbatim rewrite text. "
                            "Keep suggested_language grounded in the actual clause and avoid introducing unrelated company names or deal-specific facts."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Clause Type: {c_type}\n"
                            f"Risk Score: {risk}\n"
                            f"Market Benchmark: {benchmark}\n"
                            f"Clause Text:\n{text}"
                        ),
                    },
                ],
            )
            payload = json.loads(response.output_text)
            reasoning_results[idx] = {
                "explanation": payload.get("explanation", ""),
                "worst_case_scenario": payload.get("worst_case_scenario", ""),
                "suggested_language": _sanitize_suggested_language(
                    payload.get("suggested_language", ""),
                    c_type,
                    text,
                    benchmark,
                ),
                "negotiation_priority": payload.get("negotiation_priority", ""),
                "founder_action": payload.get("founder_action", ""),
            }
        except Exception as e:
            logger.error(f"Error reasoning clause {idx}: {e}")
            reasoning_results[idx] = _offline_reasoning_bundle(
                clause_type=c_type,
                clause_text=text,
                risk=risk,
                benchmark=benchmark,
            )
            
    return {"reasoning": reasoning_results}
