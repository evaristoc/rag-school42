"""
Added as domain although it is infrastructure
due to time constraint
"""
import time
import logging
from typing import List, cast
from sentence_transformers import CrossEncoder
from src.domain.contracts.dtos.query_result_dto import QueryResult


logger = logging.getLogger(__name__)
# Loaded ONCE when the module is first imported anywhere in the app
_GLOBAL_CROSS_ENCODER_MODEL = None


def get_shared_cross_encoder(ec_model: str) -> CrossEncoder | None:
    global _GLOBAL_CROSS_ENCODER_MODEL
    if _GLOBAL_CROSS_ENCODER_MODEL is None:
        start_time = time.perf_counter()
        logger.debug("[dependencies] Loading CrossEncoder")
        _GLOBAL_CROSS_ENCODER_MODEL = cast(CrossEncoder | None,
                                           CrossEncoder(ec_model))
        elapsed_loading = time.perf_counter() - start_time
        logger.debug("   >>> Loaded CrossEncoder in %.4f seconds",
                     elapsed_loading)
    return _GLOBAL_CROSS_ENCODER_MODEL


class CrossEncoderReranker:
    def __init__(self,
                 ce_model: str,
                 ce_min_pool_size: int) -> None:
        self._model = get_shared_cross_encoder(ce_model)
        self._ce_min_pool_size = ce_min_pool_size

    def rerank(self,
               question: str,
               results: List[QueryResult]
               ) -> List[QueryResult]:
        # TODO add error handling here too!
        if self._model is None:
            logger.warning("Unable to start cross encoder - skipping it.")
            return results
        if len(results) < self._ce_min_pool_size:
            logger.warning("Not enough query results for cross encoding -"
                           " skipping it.")
            return results
        logger.info("[START]>>> Starting reranking"
                    f"(crossencoding) of {len(results)} records... <<<")
        # Prepare pairs for joint cross-encoder attention
        pairs = [(question, res.text) for res in results]
        # Compute deep relevance scores
        scores = self._model.predict(pairs)
        # Update QueryResult DTOs immutably with new scores
        scored_results = [
           res.model_copy(update={"score": float(score)})
           for res, score in zip(results, scores)
        ]
        # Sort descending by the cross-encoder relevance score
        # and slice to top_k
        scored_results.sort(key=lambda x: x.score, reverse=True)
        logger.info("[SUCCESS]   >>> reranking completed.")
        return scored_results
