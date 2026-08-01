from app.agents.state import ContractState
from app.ml.embedder import vector_embedder
import logging

logger = logging.getLogger(__name__)

def market_comparison_node(state: ContractState) -> ContractState:
    """
    Node 4: Market Comparison
    Finds similar clauses via Qdrant vector search filtered by context.
    """
    logger.info("LangGraph Node 4: Market Comparison")
    
    clauses = state.get("clauses", [])
    classified = state.get("classified_clauses", [])
    community_benchmarks = state.get("community_benchmarks", {})
    
    comparisons = {}
    
    for c in classified:
        idx = c["clause_index"]
        text = clauses[idx]
        c_type = c["clause_type"]
        
        # Search Qdrant
        results = vector_embedder.search_similar(text, c_type, limit=1)
        
        if results:
            best_match = results[0]["payload"].get("benchmark_text", "Standard market language not found.")
            comparisons[idx] = best_match
        else:
            fallback_benchmark = community_benchmarks.get(c_type, {})
            comparisons[idx] = (
                fallback_benchmark.get("benchmark_text")
                or fallback_benchmark.get("common_language")
                or "No market benchmark available."
            )
            
    return {"comparisons": comparisons}
