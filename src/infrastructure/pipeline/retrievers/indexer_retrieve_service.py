import logging
from typing import List
from src.domain.contracts.dtos.query_result_dto import QueryResult
from src.domain.ports.retrievers.retrievers import IRetriever

logger = logging.getLogger(__name__)


class IndexerRetrieveService:
    def __init__(self,
                 times_k: float) -> None:
        self.times_k = times_k

    def combined_indexers_retrieval(
              self,
              question: list[str],
              retrievers: List[IRetriever],
              k: int,
            ) -> List[List[List[QueryResult]]]:
        hybrid_results: List[List[List[QueryResult]]] = []
        for retriever_idx, retriever in enumerate(retrievers):
            retriever_name = type(retriever).__name__
            # it is batched, so it is a list of lists (retrievers)
            # of lists (questions) of QueryResults
            hybrid_results.append(retriever
                                  .index_retrieve(
                                          question,
                                          k=int(k * self.times_k)))
            logger.debug("[objects] Retriever"
                         f"{retriever_idx} ({retriever_name})"
                         f"returned {len(hybrid_results[-1])} results.")
        return hybrid_results
