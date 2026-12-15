import logging
from typing import List
from src.errors.base_errors import ErrorContext
from src.errors.domain_errors import IndexerError, EnsembleRetrievalError
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
                                    ValidRetrievalConfig)
from src.domain.ports.retrievers.retrievers import IRetriever
from src.domain.contracts.dtos.query_result_dto import QueryResult
from src.infrastructure.pipeline.retrievers.indexer_retrieve_service import (
                                                    IndexerRetrieveService)
from src.infrastructure.pipeline.retrievers.rrfusion_service import (
                                                    EnsembleRetrievalOptimizer)
from src.infrastructure.pipeline.retrievers.crossencoder_service import (
                                                    CrossEncoderReranker)

logger = logging.getLogger(__name__)


class EnsembleRetrieverAdapter:
    def __init__(self,
                 config: ValidRetrievalConfig) -> None:
        self.k = config.k
        self.times_k = config.times_k
        if self.k * self.times_k > 30 and self.k > 10:
            print("Retrieval would be slow for large times_k and k >= 10. "
                  "Setting times_k to 1.0. Please reduce the times_k value. "
                  f"k: {self.k}, times_k: {self.times_k}")
        times_k = config.times_k if self.k * config.times_k <= 30 else 1.0
        self._indexer_retrieval_service = IndexerRetrieveService(
            times_k=times_k
        )
        # Instantiate the pure domain service inside the adapter boundary
        self._rr_fusion_service = EnsembleRetrievalOptimizer(
            rrf_weights=config.rrf_weights,
            rrf_k=config.rrf_k
        )
        self._reranker_service = CrossEncoderReranker(
            ce_model=config.ce_model,
            ce_min_pool_size=config.ce_min_pool_size
        )

    @error_contextualizer(stage="retrieval", operation="ensemble_retrieval")
    def execute_search_and_rr(self,
                              question: list[str],
                              retrievers: List[IRetriever],
                              use_ce: bool = False
                              ) -> List[List[QueryResult]]:
        # Translates port execution call into the domain service
        # optimization flow
        reranked_results: List[QueryResult]
        final_results: List[List[QueryResult]] = []
        if len(retrievers) == 0:
            logger.warning("No retrievers: not executing rr's")
            return []
        try:
            hybrid_results: List[List[List[QueryResult]]] = self\
                ._indexer_retrieval_service.combined_indexers_retrieval(
                    question=question,
                    retrievers=retrievers,
                    k=self.k)
            if len(hybrid_results) == 0 or hybrid_results[0] is None:
                raise IndexerError(
                    "FATAL: no data could be retrieved from indexers."
                    "Exiting.")
            logger.info("[START]>>> Starting reranking services... <<<")
            for *question_group, q in zip(*hybrid_results, question):
                logger.debug("this is the query and the k: "
                             f"{question} - {self.k}")
                fused_results: List[QueryResult] = []
                if len(retrievers) == 1:
                    fused_results = question_group[0]
                else:
                    fused_results = self\
                        ._rr_fusion_service.retrieve_and_fuse(
                            question=q,
                            results=question_group)
                if not use_ce:
                    reranked_results = fused_results[:]
                else:
                    reranked_results = self\
                        ._reranker_service.rerank(
                            question=q,
                            results=fused_results)
                final_results.append(reranked_results[:self.k])
            logger.info("[SUCCESS]   >>> Reranking services complete.")
            # print('test', len(reranked_results), len(reranked_results[0]))
            return final_results
        except IndexerError:
            # Allow clean bubbling of known indexer infrastructure errors
            # from sub-retrievers
            raise
        except Exception as err:
            # Translate raw unexpected or low-level failures
            # into the infrastructure boundary exception
            raise EnsembleRetrievalError(
                f"Ensemble retrieval execution failed for query:"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=self.__class__.__name__,
                    data={
                        "retriever_count": len(retrievers),
                        "top_k": self.k,
                    },
                )
            ) from err
