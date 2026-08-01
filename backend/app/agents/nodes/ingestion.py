from app.agents.state import ContractState
from app.utils.pdf_parser import extract_clauses_with_pages, split_text_into_clauses
import logging

logger = logging.getLogger(__name__)

def ingestion_node(state: ContractState) -> ContractState:
    """
    Node 1: Ingestion
    Takes the raw text from state, splits it into constituent clauses.
    We return ONLY the updated keys to avoid mutating other state improperly.
    """
    logger.info(f"LangGraph Node 1: Ingestion for contract {state['contract_id']}")
    
    pages_data = state.get("pages_data", [])

    if pages_data:
        clause_data = extract_clauses_with_pages(pages_data)
        clauses = [item["text"] for item in clause_data]
        clause_pages = [item["page_number"] for item in clause_data]
    else:
        raw_text = state.get("raw_text", "")
        clauses = split_text_into_clauses(raw_text)
        clause_pages = [None for _ in clauses]
    
    return {
        "clauses": clauses,
        "clause_pages": clause_pages,
    }
