import logging
from typing import List
from src.errors.domain_errors import AppUnhandledException
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
                                            ValidRetrievalConfig)
from src.domain.contracts.dtos.query_result_dto import QueryResult
from src.domain.contracts.dtos.minimal_source_dto import MinimalSource
from src.domain.contracts.dtos.dataset_inputs_dtos import (RagDataset)
from src.domain.contracts.dtos.dataset_results_dtos import (
                                            StudentSearchResults,
                                            MinimalSearchResults,)
from src.application.pipeline_runner import PipelineRunner
from src.application.data_processor import (DataProcessor)

logger = logging.getLogger(__name__)


class SearchPipelineRunner(PipelineRunner):
    """Application Use Case Service: Orchestrates read-side retrieval
    against existing index storage."""

    @error_contextualizer(
        stage="pipeline_execution",
        operation="retrieval_orchestration",
        custom_exception=AppUnhandledException,
    )
    def execute(self,
                uragdataset: RagDataset,
                config: ValidRetrievalConfig
                ) -> StudentSearchResults:
        """Assembles existing persistence stores and executes
        polymorphic hybrid search."""
        logger.info("[START]>>> Executing retrieval search for queries")
        if self.manager is None:
            raise AppUnhandledException("FATAL: manager was not correctly set "
                                        f"on search pipeline: {__name__}")
        try:
            msrs: List[MinimalSearchResults] = []
            questions: list[str] = []
            for uq in uragdataset.rag_questions:
                questions.append(uq.question.lower())
            print('questions in runner', len(questions))
            results: List[List[QueryResult]] = self.manager\
                .indexes_retrieve(
                question=questions,
                config=config)
            for uq, r in zip(uragdataset.rag_questions, results):
                mss: List[MinimalSource] = DataProcessor\
                    .qrlist_to_mslist(r)
                msr: MinimalSearchResults = DataProcessor\
                    .create_search_results(q=uq.question,
                                           mss=mss,
                                           id=uq.question_id)
                msrs.append(msr)
            logger.info("[SUCCESS]   >>> Retrieval completed.")
            return StudentSearchResults(search_results=msrs,
                                        k=config.k)
        except Exception as err:
            raise Exception(err)
