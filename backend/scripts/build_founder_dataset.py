import csv
import json
import random
from collections import defaultdict
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
SOURCE_DATASET = BASE_DIR / "ml_training" / "data" / "processed" / "risk_dataset_cuad_balanced.csv"
OUTPUT_DIR = BASE_DIR / "ml_training" / "data" / "processed"

CUSTOM_LABELS = [
    "Preamble / Parties",
    "Services / Scope",
    "Fees / Payment",
    "Confidentiality",
    "Notices",
    "Data Protection",
    "Support / SLA",
    "Acceptance Criteria",
]

HIGH_VALUE_REVIEW_LABELS = {
    "Governing Law",
    "Termination For Convenience",
    "Renewal Term",
    "Limitation Of Liability",
    "Cap On Liability",
    "Uncapped Liability",
    "Anti-Assignment",
    "Change Of Control",
    "IP Ownership Assignment",
    "Fees / Payment",
    "Confidentiality",
    "Data Protection",
    "Support / SLA",
    "Exclusivity",
    "Non-Compete",
    "Most Favored Nation",
    "Insurance",
    "License Grant",
    "Affiliate License-Licensor",
    "Affiliate License-Licensee",
    "Non-Transferable License",
    "Third Party Beneficiary",
}

DATASET_SCHEMA = {
    "dataset_name": "founder_contract_dataset_v2",
    "description": (
        "Founder-focused contract clause classification and risk dataset built from "
        "CUAD-derived clauses plus curated operational clause families needed for "
        "startup contract negotiation workflows."
    ),
    "base_source": "risk_dataset_cuad_balanced.csv",
    "jurisdiction_focus": "India-first commercial contracting with global SaaS patterns",
    "custom_labels": CUSTOM_LABELS,
    "provenance_tiers": {
        "gold_review_queue": "High-priority rows selected for manual legal review",
        "silver_cuad": "CUAD-derived rows with reliable clause classes and heuristic risk labels",
        "silver_founder": "Curated founder-focused synthetic rows with realistic contract framing",
    },
}


def load_base_rows() -> list[dict]:
    with SOURCE_DATASET.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = []
        for index, row in enumerate(reader, start=1):
            label = row["clause_type"].strip()
            rows.append(
                {
                    "row_id": f"cuad-{index}",
                    "clause_text": row["clause_text"].strip(),
                    "clause_label": label,
                    "risk_label": int(row["risk_label"]),
                    "dataset_source": "cuad_balanced",
                    "source_file": row.get("source_file", ""),
                    "contract_filename": row.get("contract_filename", ""),
                    "label_origin": "cuad",
                    "annotation_quality": "expert_clause_plus_heuristic_risk",
                    "provenance_tier": "silver_cuad",
                    "jurisdiction": infer_jurisdiction(label, row["clause_text"]),
                    "contract_family": infer_contract_family(label),
                    "review_priority": review_priority(label, "silver_cuad"),
                    "confidence_score": confidence_score("silver_cuad", label),
                    "realism_score": 0.9,
                    "review_notes": review_note(label, "silver_cuad"),
                }
            )
    return rows


def infer_jurisdiction(label: str, text: str) -> str:
    text_lower = text.lower()
    if "india" in text_lower or "gst" in text_lower or "bengaluru" in text_lower or "mumbai" in text_lower:
        return "India"
    if "delaware" in text_lower or "new york" in text_lower or "united states" in text_lower:
        return "United States"
    if label in {"Governing Law", "Fees / Payment", "Data Protection", "Notices"}:
        return "Multi-jurisdiction"
    return "General Commercial"


def infer_contract_family(label: str) -> str:
    families = {
        "Preamble / Parties": "General Commercial",
        "Services / Scope": "Services",
        "Fees / Payment": "Commercial",
        "Confidentiality": "Information Rights",
        "Notices": "General Commercial",
        "Data Protection": "Privacy",
        "Support / SLA": "SaaS Operations",
        "Acceptance Criteria": "Delivery",
        "Governing Law": "Dispute",
        "Termination For Convenience": "Termination",
        "Renewal Term": "Term",
        "Limitation Of Liability": "Liability",
        "Cap On Liability": "Liability",
        "Uncapped Liability": "Liability",
        "Anti-Assignment": "Transfer",
        "Change Of Control": "Transfer",
        "IP Ownership Assignment": "IP",
    }
    return families.get(label, "General Commercial")


def review_priority(label: str, provenance_tier: str) -> str:
    if label in HIGH_VALUE_REVIEW_LABELS:
        return "high"
    if provenance_tier == "silver_founder":
        return "medium"
    return "low"


def confidence_score(provenance_tier: str, label: str) -> float:
    base = {
        "silver_cuad": 0.82,
        "silver_founder": 0.72,
        "gold_review_queue": 0.95,
    }[provenance_tier]
    if label in HIGH_VALUE_REVIEW_LABELS:
        base -= 0.05
    return round(max(0.55, min(0.98, base)), 2)


def review_note(label: str, provenance_tier: str) -> str:
    if provenance_tier == "silver_cuad":
        return f"Review risk label calibration for {label} against founder negotiation expectations."
    return f"Custom founder-focused example for {label}; verify realism, one-sidedness, and negotiation posture."


def build_custom_templates() -> dict:
    return {
        "Preamble / Parties": [
            ('This Master Services Agreement ("Agreement") is entered into between {provider} ("Provider") and {customer} ("Customer").', 0),
            ('This Agreement is made effective as of {date} by and between {provider}, a company incorporated under the laws of India, and {customer}.', 0),
            ('This Agreement is entered into by {customer} and any of its current or future affiliates whether or not specifically named herein.', 1),
            ('Provider may substitute affiliates as the contracting party at its sole discretion without notice to Customer.', 1),
        ],
        "Services / Scope": [
            ("Provider shall deliver only the services expressly described in each signed order form and no additional services will be implied.", 0),
            ("The scope of services, milestones, and acceptance criteria will be defined in mutually executed statements of work.", 0),
            ("Provider shall perform any services requested by Customer from time to time, whether or not included in a written statement of work.", 1),
            ("Customer may unilaterally expand the service scope and Provider shall comply without additional fees or schedule changes.", 1),
        ],
        "Fees / Payment": [
            ("Customer shall pay undisputed invoices within thirty days of receipt, and Provider may suspend services only after written notice and a cure period.", 0),
            ("Fees are fixed in the applicable order form and may be changed only by mutual written agreement, and all amounts are exclusive of applicable GST.", 0),
            ("Provider may revise pricing at any time upon posting updated rates to its website, and all outstanding invoices are immediately due upon demand.", 1),
            ("Late payments will accrue interest at the maximum amount permitted by law and Customer shall also pay all collection costs, legal fees, GST consequences, and recovery expenses without limitation.", 1),
        ],
        "Confidentiality": [
            ("Each party shall keep the other party's Confidential Information confidential and use it solely to perform this Agreement, subject to customary exclusions.", 0),
            ("Confidential Information may be disclosed only to employees and advisors with a need to know and bound by similar obligations.", 0),
            ("Each party shall implement reasonable safeguards to protect Confidential Information and shall promptly notify the other party of any unauthorized access or disclosure.", 0),
            ("Provider shall return or securely destroy Customer Confidential Information upon termination, except to the extent retention is required by applicable law.", 0),
            ("Customer's confidentiality obligations are perpetual and apply to all information obtained from Provider whether or not marked confidential.", 1),
            ("Provider may use Customer Confidential Information for internal analytics, product improvement, and any other business purpose.", 1),
            ("Provider may disclose Customer Confidential Information to any current or future affiliate, contractor, or investor without obtaining prior consent from Customer.", 1),
            ("Confidentiality obligations will not apply to information that Provider considers commercially useful, whether or not it was originally disclosed in confidence.", 1),
        ],
        "Notices": [
            ("All notices under this Agreement must be in writing and sent to the designated email addresses, with physical delivery required only where mandated by law, including notices under applicable Indian law.", 0),
            ("A notice will be deemed received when delivered by email and confirmed by the receiving party's mail server.", 0),
            ("Each party may update its notice details by written notice, and any such change will take effect only after actual receipt by the other party.", 0),
            ("Termination, breach, and renewal opt-out notices must clearly identify the Agreement, the sending party, and the effective date of the notice.", 0),
            ("Customer shall be deemed to have received notice upon Provider posting an update anywhere on its website.", 1),
            ("Only Provider may change its notice details without notice, and Customer remains responsible for using the updated address immediately.", 1),
            ("Provider may deliver binding legal notices through in-product banners or dashboard alerts without any separate communication to Customer.", 1),
            ("Any notice sent by Customer using an address other than Provider's then-current unpublished internal legal address will be invalid.", 1),
        ],
        "Data Protection": [
            ("Provider shall process Customer personal data solely on documented instructions, implement reasonable technical and organizational safeguards, and support compliance with applicable Indian data protection law.", 0),
            ("Provider will notify Customer without undue delay of any confirmed personal data breach affecting Customer data.", 0),
            ("Provider shall use subprocessors only under written agreements imposing materially equivalent data protection obligations.", 0),
            ("Upon request, Provider shall reasonably assist Customer with data subject requests, audits, and incident investigations concerning Customer personal data.", 0),
            ("Provider may transfer, combine, monetize, and retain Customer personal data for any commercial purpose after termination.", 1),
            ("Customer consents to unrestricted cross-border transfers of personal data without additional security measures, subprocessors disclosure, or India-specific compliance obligations.", 1),
            ("Provider may share Customer personal data with partners for benchmarking, model training, and commercial analytics on an irreversible basis determined solely by Provider.", 1),
            ("Provider has no obligation to disclose subprocessors, security controls, or breach remediation measures relating to Customer personal data.", 1),
        ],
        "Support / SLA": [
            ("Provider shall use commercially reasonable efforts to maintain 99.9% monthly uptime and respond to critical support tickets within four business hours.", 0),
            ("Support hours, response times, and service credits will be governed by the service level schedule attached to this Agreement.", 0),
            ("Critical severity incidents affecting production use will be worked continuously until a service-restoring workaround or fix is deployed.", 0),
            ("Customer will receive service credits for repeated SLA breaches as set out in the support schedule, without prejudice to other contractual remedies expressly preserved.", 0),
            ("Provider may suspend support services at any time and makes no commitment regarding uptime, response times, or incident resolution.", 1),
            ("Any downtime, outage, or service degradation shall not give Customer any right to refund, credit, or termination.", 1),
            ("Provider may classify all incidents in its sole discretion and may downgrade or close support requests without Customer approval.", 1),
            ("Scheduled maintenance, emergency outages, third-party failures, and internal operational issues will never count toward any uptime commitment.", 1),
        ],
        "Acceptance Criteria": [
            ("Deliverables will be deemed accepted only after Customer confirms that the agreed acceptance criteria have been satisfied.", 0),
            ("Customer shall review each deliverable within ten business days and provide specific rejection reasons tied to the written acceptance criteria.", 0),
            ("If Customer reasonably rejects a deliverable for failure to meet agreed acceptance criteria, Provider shall promptly correct the nonconformity and resubmit the deliverable for review.", 0),
            ("Acceptance criteria will be documented in the relevant statement of work and may include functional, security, and performance requirements.", 0),
            ("All deliverables shall be automatically accepted upon delivery regardless of defects, testing, or nonconformity.", 1),
            ("Customer may reject deliverables only for material defects identified solely by Provider acting in its own reasonable discretion.", 1),
            ("Provider may deem any deliverable accepted if Customer requests changes after delivery, whether or not the original acceptance criteria were satisfied.", 1),
            ("Deliverables not expressly rejected within two business days will be deemed fully accepted even if Customer has not had reasonable time to test them.", 1),
        ],
        "Exclusivity": [
            ("Customer appoints Provider as a preferred supplier for the services, but may continue engaging other vendors at its discretion.", 0),
            ("Any exclusivity commitment will apply only to the named product line and only during the active subscription term.", 0),
            ("Customer shall purchase all competing services exclusively from Provider and shall not engage any alternate vendor during the term.", 1),
            ("Provider will be the sole and exclusive technology partner for all current and future initiatives of Customer, whether or not they relate to the services described in this Agreement.", 1),
        ],
        "Non-Compete": [
            ("Neither party shall use the other party's Confidential Information to build a directly competing product during the term of this Agreement.", 0),
            ("Any non-compete restriction will apply only to named employees with access to trade secrets and only for a commercially reasonable period.", 0),
            ("Customer shall not develop, market, invest in, or support any product or service that competes directly or indirectly with Provider anywhere in the world.", 1),
            ("For three years after termination, Customer and its affiliates shall not engage in any competing business in any market served by Provider.", 1),
        ],
        "Most Favored Nation": [
            ("If Provider offers materially better commercial terms to a substantially similar customer at a comparable volume, Customer may request equivalent pricing for future renewals.", 0),
            ("Any most-favored pricing review will apply only to similarly situated customers in the same territory and contract category.", 0),
            ("Provider warrants that Customer will always receive terms no less favorable than those offered to any other customer under any circumstances.", 1),
            ("If Provider grants any discount, service level, or contractual concession to any customer, Customer will automatically receive the same benefit retroactively and prospectively.", 1),
        ],
        "Anti-Assignment": [
            ("Neither party may assign this Agreement without the other party's prior written consent, except to an affiliate or successor in connection with a merger or sale of substantially all assets.", 0),
            ("Customer may assign this Agreement to an affiliate or acquirer upon written notice, provided the assignee assumes all obligations under this Agreement.", 0),
            ("Customer may not assign this Agreement directly, indirectly, by operation of law, or in connection with any internal reorganization without Provider's prior written consent in its sole discretion.", 1),
            ("Any attempted assignment by Customer will be void and will entitle Provider to terminate this Agreement immediately without cure.", 1),
        ],
        "Change Of Control": [
            ("A change of control of either party will not require consent, provided the surviving entity assumes this Agreement and gives prompt notice to the other party.", 0),
            ("This Agreement may be assigned in connection with a bona fide merger, acquisition, or sale of substantially all assets without separate approval.", 0),
            ("Any change of control involving Customer will require Provider's prior written consent, and failure to obtain consent will constitute an immediate material breach.", 1),
            ("Provider may terminate this Agreement immediately upon any direct or indirect change of control of Customer, whether or not the services remain unaffected.", 1),
        ],
        "Insurance": [
            ("Provider shall maintain commercially reasonable insurance coverage, including professional liability and cyber insurance, during the term of this Agreement.", 0),
            ("Upon written request, Provider will furnish certificates of insurance evidencing the required coverage.", 0),
            ("Provider shall maintain unlimited insurance coverage of all types and amounts requested by Customer from time to time at Provider's sole cost.", 1),
            ("Provider's failure to maintain any insurance requested by Customer will constitute an immediate non-curable material breach regardless of commercial reasonableness.", 1),
        ],
        "License Grant": [
            ("Provider grants Customer a non-exclusive, non-transferable right to access and use the software during the subscription term solely for its internal business purposes.", 0),
            ("Customer may permit its employees and contractors to use the licensed service solely on Customer's behalf subject to the terms of this Agreement.", 0),
            ("Provider grants Customer a perpetual, worldwide, sublicensable right to use, modify, commercialize, and redistribute all software and documentation delivered under this Agreement without restriction.", 1),
            ("Customer shall receive an unrestricted license to all Provider technology, updates, tools, and derivative works whether or not developed specifically for Customer.", 1),
        ],
        "Affiliate License-Licensor": [
            ("The license may be granted by Provider or its affiliates, and each such licensor affiliate will be entitled to the protections of this Agreement.", 0),
            ("Provider's affiliates may provide portions of the licensed service, provided Provider remains responsible for their performance under this Agreement.", 0),
            ("Any affiliate of Provider may enforce this Agreement directly against Customer and expand the licensed scope at its discretion without additional documentation.", 1),
            ("Provider may transfer Customer's licensed usage to any current or future affiliate without notice, and each affiliate may impose its own additional terms.", 1),
        ],
        "Affiliate License-Licensee": [
            ("Customer and its controlled affiliates may access and use the service for their internal business operations under Customer's administrative control.", 0),
            ("Use by Customer affiliates is permitted so long as Customer remains responsible for compliance and payment obligations.", 0),
            ("Only Customer's named legal entity may use the licensed service, and no affiliate, contractor, subsidiary, or group company may access it under any circumstances.", 1),
            ("Any affiliate access by Customer will require a separate full-fee contract at Provider's sole discretion even if such affiliate is under common control and uses the same environment.", 1),
        ],
        "Non-Transferable License": [
            ("The license granted under this Agreement is personal to Customer, non-exclusive, and non-transferable except as expressly permitted in connection with an allowed assignment.", 0),
            ("Customer may not transfer or sublicense the license except to approved affiliates using the service solely for Customer's internal business purposes.", 0),
            ("The license is strictly personal, non-transferable, non-delegable, and non-sublicensable, and any internal restructuring, merger, or group-company use will automatically terminate the license.", 1),
            ("Any change in Customer's ownership, control, or internal operating structure shall be deemed an impermissible transfer of the license unless Provider gives prior written consent in its sole discretion.", 1),
        ],
        "Third Party Beneficiary": [
            ("Except as expressly stated, this Agreement does not create any third-party beneficiary rights.", 0),
            ("Provider's licensors and subcontractors may rely on the limitations of liability and disclaimer provisions solely to the extent necessary to protect their pass-through rights.", 0),
            ("All current and future affiliates, investors, contractors, licensors, and customers of Provider will be deemed intended third-party beneficiaries with independent enforcement rights under this Agreement.", 1),
            ("Any party that benefits directly or indirectly from the services may enforce this Agreement against Customer as a third-party beneficiary.", 1),
        ],
        "Warranty Duration": [
            ("Provider warrants for ninety days after delivery that the services will materially conform to the agreed specifications.", 0),
            ("The limited warranty period for deliverables will run for sixty days from Customer acceptance.", 0),
            ("Any warranty provided by Provider will expire five business days after delivery whether or not Customer has had a reasonable opportunity to test the deliverables.", 1),
            ("Provider disclaims all support and remediation obligations immediately after go-live, regardless of when defects are discovered during the first month of production use.", 1),
        ],
    }


def custom_context_by_label() -> dict:
    return {
        "Preamble / Parties": [
            "The parties intend to collaborate on a {sector} software deployment in {city}.",
            "The registered office of Customer is located in {city}, India.",
            "This agreement relates to a pilot rollout for the Customer's {sector} platform.",
        ],
        "Services / Scope": [
            "The services will be delivered under Order Form OF-{num} for Customer's {sector} workflow in {city}.",
            "Any change request must be documented against Statement of Work SOW-{num}.",
            "Implementation support will be provided remotely and, where agreed, on site in {city}.",
        ],
        "Fees / Payment": [
            "Invoices will reference Purchase Order PO-{num} and the applicable GST details.",
            "Customer's finance team in {city} will process valid invoices through its standard accounts payable workflow.",
            "Any withholding required by Indian tax law shall be documented by Customer.",
        ],
        "Confidentiality": [
            "This includes product roadmaps, pricing, architecture, and customer data relating to the {sector} business.",
            "The parties acknowledge that unauthorized disclosure may materially harm the business conducted from {city}.",
            "Confidential Information excludes information independently developed without use of the other party's materials.",
        ],
        "Notices": [
            "The designated notice contact for Customer is its legal team in {city}.",
            "Each party must keep its registered office and notice email details current throughout the term.",
            "Notices relating to termination or breach must clearly reference the Agreement and the relevant order form number.",
        ],
        "Data Protection": [
            "The services may involve employee and customer personal data originating in India.",
            "Provider shall maintain records of subprocessors engaged for the {sector} deployment.",
            "Security controls must be proportionate to the sensitivity of the personal data handled in {city}.",
        ],
        "Support / SLA": [
            "Support coverage applies to production incidents affecting Customer's live users in {city}.",
            "Incident priority levels will be tracked through the shared support portal for the {sector} deployment.",
            "Service credits, if any, must be itemized in the next monthly invoice.",
        ],
        "Acceptance Criteria": [
            "Acceptance testing will be performed against the agreed checklist for milestone M-{num}.",
            "Customer's product owner in {city} will confirm acceptance or rejection in writing.",
            "Nonconformities must be linked to an agreed requirement or user story in the implementation plan.",
        ],
        "Exclusivity": [
            "The parties have discussed whether Customer may continue using alternate vendors for the {sector} workflow.",
            "Any exclusivity request relates to the rollout planned in {city} and the defined order form only.",
        ],
        "Non-Compete": [
            "The restriction should be assessed against the actual competitive landscape of the {sector} market in {city}.",
            "The parties want to avoid language that prevents ordinary commercial activity beyond the services in scope.",
        ],
        "Most Favored Nation": [
            "Any pricing parity analysis should compare similarly situated customers in the same market segment.",
            "The parties expect discounting to reflect actual volume, term length, and scope for the {sector} deployment.",
        ],
        "Anti-Assignment": [
            "The parties want transfer restrictions that protect the deal but do not block routine startup financing, restructuring, or an acquisition in {city}.",
            "Assignment language should distinguish prohibited third-party transfers from legitimate affiliate or successor transactions tied to the {sector} business.",
        ],
        "Change Of Control": [
            "The company may raise capital or undergo a strategic transaction, so change-of-control language should be evaluated against real fundraising and exit scenarios in {city}.",
            "The parties want to avoid a clause that gives the counterparty a free termination right during a bona fide acquisition of the {sector} business.",
        ],
        "Insurance": [
            "Coverage expectations should reflect commercially reasonable SaaS and professional services risk for operations in {city}.",
            "Insurance documentation may be requested during procurement and annual vendor review cycles.",
        ],
        "License Grant": [
            "The license is intended to support Customer's internal use of the {sector} platform and related business operations.",
            "The parties should confirm whether contractors, implementation partners, and managed-service teams need limited access rights.",
        ],
        "Affiliate License-Licensor": [
            "Provider may use group entities to support delivery, but accountability should remain centralized for the {sector} engagement.",
            "Affiliate participation should not change the negotiated commercial or risk allocation for Customer's rollout in {city}.",
        ],
        "Affiliate License-Licensee": [
            "Customer may need affiliate access across group companies using the same deployment in India and other supported territories.",
            "Any affiliate-use restriction should be measured against the actual corporate structure supporting the {sector} business.",
        ],
        "Non-Transferable License": [
            "The parties should distinguish normal group-company use and bona fide corporate transactions from abusive license transfers.",
            "Transfer restrictions should not block routine restructuring or acquisition planning for a startup operating from {city}.",
        ],
        "Third Party Beneficiary": [
            "The parties want to avoid accidental enforcement rights being granted to unrelated parties outside the deal structure.",
            "Any third-party beneficiary carve-out should be narrowly limited to the specific provisions that genuinely need pass-through protection.",
        ],
        "Warranty Duration": [
            "The warranty period should be long enough for Customer's team in {city} to test the deliverables in a realistic production environment.",
            "The parties want a warranty window that reflects the complexity of the {sector} implementation rather than an artificial rush to acceptance.",
        ],
    }


def india_specific_rows() -> list[dict]:
    rows = [
        ("This Agreement shall be governed by the laws of India and subject to the exclusive jurisdiction of the courts at Bengaluru, Karnataka.", "Governing Law", 0),
        ("All fees are exclusive of GST, and Customer shall pay applicable GST only against a valid tax invoice issued in accordance with Indian law.", "Fees / Payment", 0),
        ("Provider may process and transfer Customer personal data outside India without any contractual safeguards, localization consideration, or disclosure of subprocessors.", "Data Protection", 1),
        ("A valid legal notice under this Agreement may be served by email to the designated notice address and, where required, by courier to the registered office address of the relevant Indian entity.", "Notices", 0),
        ("Customer agrees that any dispute shall be heard only in a forum selected by Provider outside India, regardless of where the services are delivered or where Customer is based.", "Governing Law", 1),
        ("Provider shall issue GST-compliant invoices and Customer shall deduct tax at source only where required under applicable Indian law.", "Fees / Payment", 0),
        ("The parties shall support compliance with the Digital Personal Data Protection Act and related Indian privacy obligations applicable to the services.", "Data Protection", 0),
        ("Support requests marked critical by Customer's India operations team will receive an initial response within four business hours.", "Support / SLA", 0),
        ("Provider may revise pricing to reflect changes in GST, withholding tax, or other indirect taxes only after prior written notice and mutual agreement where the commercial impact is material.", "Fees / Payment", 0),
        ("Provider may collect, combine, and analyze personal data originating in India for any internal or commercial purpose without providing Customer a meaningful opt-out or audit right.", "Data Protection", 1),
        ("Any notice under this Agreement sent to Customer's registered office in India will be effective only if also copied to the designated legal notice email.", "Notices", 0),
        ("Customer will not be entitled to any service credit, refund, or termination right for outages affecting its India-based users during festivals, public holidays, or high-volume periods.", "Support / SLA", 1),
        ("Provider shall treat all implementation materials and business process documents shared by Customer in India as Confidential Information subject to mutual confidentiality obligations.", "Confidentiality", 0),
        ("Deliverables for Customer's India rollout will be deemed accepted only after the agreed user acceptance tests and security review checkpoints are completed.", "Acceptance Criteria", 0),
        ("Any dispute arising out of this Agreement shall be resolved exclusively in a foreign forum selected by Provider, and Customer waives any objection based on inconvenience or local law.", "Governing Law", 1),
        ("Provider may disclose Customer's Confidential Information to offshore contractors and affiliates without any obligation to impose equivalent confidentiality safeguards.", "Confidentiality", 1),
        ("A change of control of Customer shall not require Provider consent, provided the surviving entity assumes this Agreement in writing and gives prompt notice.", "Change Of Control", 0),
        ("Any merger, acquisition, or sale of substantially all assets involving Customer will require Provider's prior written consent in its sole discretion, failing which Provider may terminate immediately.", "Change Of Control", 1),
        ("Provider warrants for ninety days after delivery that the services will materially conform to the agreed specifications.", "Warranty Duration", 0),
        ("Provider disclaims all warranties after five business days from delivery and will have no obligation to remedy nonconformities reported thereafter.", "Warranty Duration", 1),
        ("Customer may assign this Agreement to an affiliate or successor in connection with a bona fide restructuring or acquisition on written notice to Provider.", "Anti-Assignment", 0),
        ("Any attempted assignment by Customer, whether direct, indirect, or by operation of law, will be void and constitute a non-curable material breach allowing immediate termination by Provider.", "Anti-Assignment", 1),
    ]

    enriched = []
    for index, (text, label, risk_label) in enumerate(rows, start=1):
        enriched.append(
            {
                "row_id": f"india-{index}",
                "clause_text": text,
                "clause_label": label,
                "risk_label": risk_label,
                "dataset_source": "founder_india_v2",
                "source_file": "founder_india_v2",
                "contract_filename": f"india_template_{index}",
                "label_origin": "custom_founder",
                "annotation_quality": "curated_india_specific",
                "provenance_tier": "silver_founder",
                "jurisdiction": "India",
                "contract_family": infer_contract_family(label),
                "review_priority": review_priority(label, "silver_founder"),
                "confidence_score": confidence_score("silver_founder", label),
                "realism_score": 0.88,
                "review_notes": review_note(label, "silver_founder"),
            }
        )
    return enriched


def build_custom_rows() -> list[dict]:
    templates = build_custom_templates()
    contexts = custom_context_by_label()
    providers = [
        "Clause Labs Private Limited",
        "Nimbus Legal Technologies Pvt. Ltd.",
        "Alpha Counsel Systems Private Limited",
        "Foundry Software Solutions Private Limited",
    ]
    customers = [
        "Acme Startup Private Limited",
        "BluePeak Ventures Private Limited",
        "Northstar Commerce Labs Private Limited",
        "Vertex Health Technologies Private Limited",
    ]
    dates = ["1 April 2026", "15 March 2026", "10 January 2026", "5 February 2026"]
    cities = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad"]
    sectors = ["fintech", "healthtech", "SaaS", "commerce"]

    rows = []
    counter = 1
    for label, label_templates in templates.items():
        for template_index, (template, risk_label) in enumerate(label_templates):
            for provider_index, provider in enumerate(providers):
                for customer_index, customer in enumerate(customers):
                    base_text = template.format(
                        provider=provider,
                        customer=customer,
                        date=dates[(template_index + provider_index) % len(dates)],
                    )
                    for context_index, context_template in enumerate(contexts[label]):
                        context = context_template.format(
                            city=cities[(customer_index + context_index) % len(cities)],
                            sector=sectors[(template_index + context_index) % len(sectors)],
                            num=100 + template_index * 10 + provider_index * 4 + customer_index * 3 + context_index,
                        )
                        rows.append(
                            {
                                "row_id": f"founder-{counter}",
                                "clause_text": f"{base_text} {context}",
                                "clause_label": label,
                                "risk_label": risk_label,
                                "dataset_source": "founder_templates_v2",
                                "source_file": "founder_templates_v2",
                                "contract_filename": f"{provider[:12]}__{customer[:12]}__template",
                                "label_origin": "custom_founder",
                                "annotation_quality": "synthetic_curated_realistic",
                                "provenance_tier": "silver_founder",
                                "jurisdiction": "India" if customer_index % 2 == 0 else "Global SaaS",
                                "contract_family": infer_contract_family(label),
                                "review_priority": review_priority(label, "silver_founder"),
                                "confidence_score": confidence_score("silver_founder", label),
                                "realism_score": 0.8,
                                "review_notes": review_note(label, "silver_founder"),
                            }
                        )
                        counter += 1

    return deduplicate_rows(rows + india_specific_rows())


def deduplicate_rows(rows: list[dict]) -> list[dict]:
    deduped = []
    seen = set()
    for row in rows:
        key = (row["clause_label"], row["clause_text"])
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped


def split_rows(rows: list[dict], seed: int = 42) -> tuple[list[dict], list[dict], list[dict]]:
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["clause_label"]].append(row)

    random.seed(seed)
    train, valid, test = [], [], []

    for label_rows in grouped.values():
        random.shuffle(label_rows)
        n = len(label_rows)
        if n < 10:
            train.extend(label_rows)
            continue

        valid_count = max(1, int(round(n * 0.1)))
        test_count = max(1, int(round(n * 0.1)))
        train_count = max(1, n - valid_count - test_count)

        train.extend(label_rows[:train_count])
        valid.extend(label_rows[train_count:train_count + valid_count])
        test.extend(label_rows[train_count + valid_count:train_count + valid_count + test_count])

    random.shuffle(train)
    random.shuffle(valid)
    random.shuffle(test)
    return train, valid, test


def build_gold_review_queue(rows: list[dict], limit_per_label: int = 12) -> list[dict]:
    grouped = defaultdict(list)
    for row in rows:
        if row["clause_label"] in HIGH_VALUE_REVIEW_LABELS or row["provenance_tier"] == "silver_founder":
            grouped[row["clause_label"]].append(row)

    queue = []
    for label, label_rows in grouped.items():
        sorted_rows = sorted(
            label_rows,
            key=lambda row: (
                0 if row["provenance_tier"] == "silver_founder" else 1,
                0 if row["risk_label"] == 1 else 1,
                row["confidence_score"],
            ),
        )
        for row in sorted_rows[:limit_per_label]:
            queue.append(
                {
                    **row,
                    "provenance_tier": "gold_review_queue",
                    "review_priority": "high",
                    "review_notes": (
                        f"Manual legal review required for {row['clause_label']}. "
                        "Confirm label, risk polarity, realism, and founder negotiation advice."
                    ),
                }
            )

    queue.sort(key=lambda row: (row["clause_label"], row["row_id"]))
    return queue


def write_csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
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
            ],
        )
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows: list[dict]) -> dict:
    by_label = defaultdict(int)
    by_source = defaultdict(int)
    by_tier = defaultdict(int)
    by_jurisdiction = defaultdict(int)
    for row in rows:
        by_label[row["clause_label"]] += 1
        by_source[row["dataset_source"]] += 1
        by_tier[row["provenance_tier"]] += 1
        by_jurisdiction[row["jurisdiction"]] += 1
    return {
        "total_rows": len(rows),
        "labels": dict(sorted(by_label.items())),
        "sources": dict(sorted(by_source.items())),
        "provenance_tiers": dict(sorted(by_tier.items())),
        "jurisdictions": dict(sorted(by_jurisdiction.items())),
    }


def main():
    base_rows = load_base_rows()
    custom_rows = build_custom_rows()
    merged_rows = deduplicate_rows(base_rows + custom_rows)
    train_rows, valid_rows, test_rows = split_rows(merged_rows)
    review_queue = build_gold_review_queue(merged_rows)

    dataset_path = OUTPUT_DIR / "founder_contract_dataset_v2.csv"
    train_path = OUTPUT_DIR / "founder_contract_train_v2.csv"
    valid_path = OUTPUT_DIR / "founder_contract_valid_v2.csv"
    test_path = OUTPUT_DIR / "founder_contract_test_v2.csv"
    review_queue_path = OUTPUT_DIR / "founder_contract_gold_review_queue_v2.csv"
    summary_path = OUTPUT_DIR / "founder_contract_dataset_summary_v2.json"
    schema_path = OUTPUT_DIR / "founder_contract_label_schema_v2.json"

    write_csv(dataset_path, merged_rows)
    write_csv(train_path, train_rows)
    write_csv(valid_path, valid_rows)
    write_csv(test_path, test_rows)
    write_csv(review_queue_path, review_queue)

    summary = {
        "full_dataset": summarize(merged_rows),
        "train_split": summarize(train_rows),
        "valid_split": summarize(valid_rows),
        "test_split": summarize(test_rows),
        "gold_review_queue": summarize(review_queue),
    }
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)

    schema = DATASET_SCHEMA | {
        "base_labels_count": len({row["clause_label"] for row in base_rows}),
        "custom_labels_count": len(CUSTOM_LABELS),
        "all_labels": sorted({row["clause_label"] for row in merged_rows}),
    }
    with schema_path.open("w", encoding="utf-8") as handle:
        json.dump(schema, handle, indent=2)

    print(f"Wrote merged dataset to {dataset_path}")
    print(f"Train/valid/test sizes: {len(train_rows)}/{len(valid_rows)}/{len(test_rows)}")
    print(f"Gold review queue size: {len(review_queue)}")
    print(f"Summary written to {summary_path}")


if __name__ == "__main__":
    main()
