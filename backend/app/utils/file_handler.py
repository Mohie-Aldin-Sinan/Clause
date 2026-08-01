import io
import logging

from docx import Document
from docx.shared import RGBColor

logger = logging.getLogger(__name__)


def _add_tracked_deletion(paragraph, text: str):
    """Add red strikethrough text simulating a tracked deletion."""
    run = paragraph.add_run(text)
    run.font.color.rgb = RGBColor(255, 0, 0)
    run.font.strike = True


def _add_tracked_insertion(paragraph, text: str):
    """Add blue underlined text simulating a tracked insertion."""
    run = paragraph.add_run(text)
    run.font.color.rgb = RGBColor(0, 0, 255)
    run.font.underline = True


def generate_redlined_document(report_data: dict) -> bytes:
    """Generate a docx review summary with simulated tracked-change styling."""
    doc = Document()
    critical_clause_types = {
        "Governing Law",
        "Limitation Of Liability",
        "Cap On Liability",
        "Uncapped Liability",
        "Termination For Convenience",
        "Anti-Assignment",
        "Change Of Control",
        "Renewal Term",
    }

    title = doc.add_heading("Redlined Contract Review", level=0)
    title.runs[0].font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)

    overall_risk = report_data.get("overall_risk_score", 0.0)
    risk_label = "HIGH" if overall_risk > 0.6 else ("MEDIUM" if overall_risk > 0.35 else "LOW")
    doc.add_paragraph(f"Overall Risk Score: {overall_risk:.2f} ({risk_label})")
    executive_summary = report_data.get("executive_summary", {})
    if executive_summary.get("recommendation"):
        p_reco = doc.add_paragraph()
        p_reco.add_run("Recommendation: ").bold = True
        p_reco.add_run(executive_summary["recommendation"])
    if executive_summary.get("review_posture"):
        p_posture = doc.add_paragraph()
        p_posture.add_run("Review Posture: ").bold = True
        p_posture.add_run(executive_summary["review_posture"])
    doc.add_paragraph("")

    top_priorities = executive_summary.get("top_negotiation_priorities", [])
    if top_priorities:
        doc.add_heading("Top Negotiation Priorities", level=1)
        for item in top_priorities:
            p_priority = doc.add_paragraph(style="List Bullet")
            p_priority.add_run(
                f"Clause {item.get('clause_index', 0) + 1} - {item.get('clause_type', 'Clause')}: "
            ).bold = True
            p_priority.add_run(item.get("reason", "Review this clause closely."))

            founder_action = item.get("founder_action")
            if founder_action:
                p_action = doc.add_paragraph(style="List Bullet 2")
                p_action.add_run("Founder Ask: ").bold = True
                p_action.add_run(founder_action)
        doc.add_paragraph("")

    missing = report_data.get("missing_clauses", [])
    if missing:
        doc.add_heading("Missing Clauses", level=1)
        for clause_name in missing:
            doc.add_paragraph(clause_name, style="List Bullet")
        doc.add_paragraph("")

    doc.add_heading("Clause Analysis", level=1)

    clause_analyses = report_data.get("clause_analysis", [])
    for clause_analysis in clause_analyses:
        idx = clause_analysis.get("index", "?")
        clause_type = clause_analysis.get("type", "Unknown")
        risk = clause_analysis.get("risk_score", 0.0)
        text = clause_analysis.get("text", "")
        working_copy = clause_analysis.get("working_copy") or {}
        reasoning = clause_analysis.get("reasoning", {})
        playbook_flags = clause_analysis.get("playbook_flags", [])
        benchmark = clause_analysis.get("market_benchmark")
        founder_revision = working_copy.get("revised_text", "").strip()

        heading_text = f"Clause {idx + 1} - {clause_type} (Risk: {risk:.2f})"
        doc.add_heading(heading_text, level=2)

        p_orig = doc.add_paragraph()
        p_orig.add_run("Original: ").bold = True
        p_orig.add_run(text)

        suggested = founder_revision or reasoning.get("suggested_language", "")
        should_show_redline = (
            bool(suggested)
            and suggested != "N/A"
            and (
                bool(founder_revision)
                or
                risk >= 0.35
                or clause_type in critical_clause_types
                or bool(playbook_flags)
            )
        )
        if should_show_redline:
            p_redline = doc.add_paragraph()
            p_redline.add_run("Founder Working Copy: " if founder_revision else "Suggested Change: ").bold = True
            _add_tracked_deletion(p_redline, text[:80] + "..." if len(text) > 80 else text)
            p_redline.add_run("  ->  ")
            _add_tracked_insertion(p_redline, suggested)

        if working_copy.get("notes"):
            p_notes = doc.add_paragraph()
            p_notes.add_run("Revision Notes: ").bold = True
            p_notes.add_run(str(working_copy["notes"]))

        explanation = reasoning.get("explanation", "")
        if explanation:
            p_exp = doc.add_paragraph()
            p_exp.add_run("Explanation: ").bold = True
            p_exp.add_run(explanation)

        worst_case = reasoning.get("worst_case_scenario", "")
        if worst_case:
            p_wc = doc.add_paragraph()
            p_wc.add_run("Worst Case: ").bold = True
            p_wc.add_run(worst_case)

        if benchmark and benchmark != "No market benchmark available.":
            p_benchmark = doc.add_paragraph()
            p_benchmark.add_run("Benchmark: ").bold = True
            p_benchmark.add_run(str(benchmark))

        founder_action = reasoning.get("founder_action", "")
        if founder_action:
            p_action = doc.add_paragraph()
            p_action.add_run("Founder Ask: ").bold = True
            p_action.add_run(founder_action)

        doc.add_paragraph("")

    violations = report_data.get("playbook_violations", {})
    if violations:
        doc.add_heading("Playbook Violations", level=1)
        for clause_idx, clause_violations in violations.items():
            for violation in clause_violations:
                doc.add_paragraph(f"Clause {clause_idx}: {violation}", style="List Bullet")

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()


def generate_clean_revised_document(report_data: dict) -> bytes:
    """Generate a clean revised draft using founder working copies when available."""
    doc = Document()
    title = doc.add_heading("Clean Revised Contract Draft", level=0)
    title.runs[0].font.color.rgb = RGBColor(0x1A, 0x1A, 0x2E)

    executive_summary = report_data.get("executive_summary", {})
    if executive_summary.get("recommendation"):
        p_reco = doc.add_paragraph()
        p_reco.add_run("Summary: ").bold = True
        p_reco.add_run(executive_summary["recommendation"])
        doc.add_paragraph("")

    clause_analyses = report_data.get("clause_analysis", [])
    for clause_analysis in clause_analyses:
        idx = clause_analysis.get("index", "?")
        clause_type = clause_analysis.get("type", "Unknown")
        text = clause_analysis.get("text", "")
        working_copy = clause_analysis.get("working_copy") or {}
        reasoning = clause_analysis.get("reasoning", {})

        final_text = (
            working_copy.get("revised_text", "").strip()
            or reasoning.get("suggested_language", "").strip()
            or text
        )
        if final_text == "N/A":
            final_text = text

        doc.add_heading(f"Clause {idx + 1} - {clause_type}", level=2)
        doc.add_paragraph(final_text)

        notes = working_copy.get("notes")
        if notes:
            p_notes = doc.add_paragraph()
            p_notes.add_run("Revision Notes: ").bold = True
            p_notes.add_run(str(notes))
        doc.add_paragraph("")

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()
