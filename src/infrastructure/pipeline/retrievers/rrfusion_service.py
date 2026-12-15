import logging
from typing import List, Dict
from src.domain.contracts.dtos.query_result_dto import QueryResult

logger = logging.getLogger(__name__)


class EnsembleRetrievalOptimizer:
    def __init__(
        self,
        rrf_weights: List[float] = [],
        rrf_k: int = 60,
    ):
        self.weights = rrf_weights
        self.rrf_k = rrf_k

    def retrieve_and_fuse(
        self,
        question: str,
        results: List[List[QueryResult]],
    ) -> List[QueryResult]:
        logger.info("[START]>>> Starting retrieve_and_fuse for query:"
                    f"{question!r} <<<")
        try:
            rrf_scores: Dict[str, float] = {}
            chunk_map: Dict[str, QueryResult] = {}
            # print(self.weights, len(results))
            if len(self.weights) != len(results):
                logger.warning("number of weights larger than number of"
                               f" retrievers: weights: {self.weights}, "
                               f"nb retrievers: {len(results)}:"
                               " Setting those values to 0 instead")
                self.weights = []
            if len(self.weights) == 0:
                self.weights = [1.0] * len(results)
            # print(self.weights)
            for retriever_idx, i_results in enumerate(results):
                weight = self.weights[retriever_idx]
                for rank, result in enumerate(i_results):
                    chunk_key: str = (
                        result.chunk_id
                        if hasattr(result, "chunk_id") and result.chunk_id
                        else str(hash(result.text))  # hash is always number
                    )
                    if chunk_key not in chunk_map:
                        chunk_map[chunk_key] = result
                        rrf_scores[chunk_key] = 0.0
                    # the higher the weight, the higher the bias to a db
                    # the higher the rrf_k, the more blended
                    increment = (
                        # weight * result.score
                        weight * (1.0 / (self.rrf_k + (rank + 1)))
                    )
                    rrf_scores[chunk_key] += increment
                    logger.debug(
                        "[calc] RRF Vote | "
                        f"Key: {chunk_key} | "
                        f"Retriever: {retriever_idx} | "
                        f"Rank: {rank} | "
                        f"Increment: {increment:.5f} | "
                        f"Running Score: {rrf_scores[chunk_key]:.5f}"
                    )
                    # print(f"increment {increment:.5f}, "
                    # f"running score {rrf_scores[chunk_key]:.5f}")
            sorted_keys = sorted(
                rrf_scores.keys(),
                key=lambda i: rrf_scores[i],
                reverse=True,
            )
            logger.debug(
                "[objects] Top evaluated keys after RRF sorting:"
                f"{[(i, rrf_scores[k]) for i, k in enumerate(sorted_keys)]}")
            fused_results = []
            for key in sorted_keys[:]:
                original_result: QueryResult = chunk_map[key]
                # fused_result = replace(
                #     original_result,
                #     score=rrf_scores[key],
                # )
                # moved to pydantic...
                fused_result = original_result.model_copy(update={
                    "score": rrf_scores[key]})
                fused_results.append(fused_result)
                logger.debug("[objects] Fused Result Selected -> ID:"
                             f"{key}, Final RRF Score: {rrf_scores[key]:.5f}")
            logger.info("[SUCCESS]   >>> retrieve_and_fuse completed.")
            if not fused_results:
                logger.warning("EnsembleRetrievalOptimizer returned ZERO"
                               f"results for query: {question!r}")
            return fused_results
        except Exception as err:
            logger.exception(err)
            raise
