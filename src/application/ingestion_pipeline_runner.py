import logging
from typing import List
from src.errors.domain_errors import (AppUnhandledException)
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.dtos.raw_document_dto import RawDocument
from src.domain.contracts.dtos.index_payload_dto import IndexPayload
from src.application.pipeline_runner import PipelineRunner


logger = logging.getLogger(__name__)


class IngestionPipelineRunner(PipelineRunner):
    """Application Use Case Service: Orchestrates sandbox setup,
    pipeline assembly, ingestion execution, output verification,
    and centralized resource safety.
    """

    @error_contextualizer(stage="pipeline_execution",
                          operation="orchestration",
                          custom_exception=AppUnhandledException)
    def execute(self, doc_list: List[RawDocument]) -> List[IndexPayload]:
        """Executes the ingestion pipeline with single-point error
        contextualization and resource safety."""
        logger.info("[START]>>> Executing pipeline ingestion... <<<")
        if self.manager is None:
            raise AppUnhandledException("FATAL: manager was not correctly set "
                                        "on ingestion pipeline: {__name__}")
        return self.manager.run_ingestion(doc_list)
