from typing import List, Dict
from src.domain.ports.retrievers.retrievers import IRetriever
from domain.contracts.dtos.query_result_dto import QueryResult


class StubRetriever(IRetriever):
    def __init__(self, predefined_results: List[QueryResult] = None):
        # Allows preloading specific chunks for deterministic test runs
        self.predefined_results = predefined_results or []
        self.call_history: List[Dict[str, any]] = []

    def retrieve(self, query: str, top_k: int) -> List[QueryResult]:
        # Track calls for verification if needed
        self.call_history.append({"query": query, "top_k": top_k})
        
        # Return slice up to top_k from the preloaded dataset
        return self.predefined_results[:top_k]