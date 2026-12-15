import logging
from typing import List, Optional, cast
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm
from src.errors.domain_errors import (
    EmptyCorpusError,
    DocumentSourceNotFoundError,
    IngestionError,
    EnsembleRetrievalError
)
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
                                            ValidRetrievalConfig)
from src.domain.contracts.dtos.raw_document_dto import RawDocument
from src.domain.ports.indexer_interface import (
                                IIndexerAdapter,
                                Savable,
                                Closable)
from src.domain.ports.ingestors.doc_processor_interface import (
                                                IDocumentProcessor)
from src.domain.ports.retrievers.retrievers import IRetriever
from src.domain.contracts.dtos.query_result_dto import QueryResult
from src.domain.contracts.dtos.index_payload_dto import IndexPayload
from src.infrastructure.pipeline.retrievers.ensemble_retriever_adapter import (
                                                EnsembleRetrieverAdapter)

logger = logging.getLogger(__name__)


class PipelineManager:
    def __init__(
        self,
        source_dir: str | None = None,
        doc_processor: IDocumentProcessor | None = None,
    ) -> None:
        self.source_dir: str | None = source_dir
        self.doc_processor: IDocumentProcessor | None = doc_processor
        self.indexers: List[IIndexerAdapter] = []
        self._ensemble_retriever: Optional[EnsembleRetrieverAdapter] = None

    @classmethod
    def assemble_ingestion_manager(cls,
                                   source_dir: str,
                                   doc_processor: IDocumentProcessor
                                   ) -> "PipelineManager":
        return cls(source_dir=source_dir,
                   doc_processor=doc_processor)

    @classmethod
    def assemble_retrieval_manager(cls) -> "PipelineManager":
        return cls()

    def register_indexer(self, indexer: IIndexerAdapter) -> None:
        """Accepts fully configured, pre-instantiated indexer adapters."""
        if indexer in self.indexers:
            logger.warning(f"Indexer {indexer!r} already registered.")
            # raise ValueError(f"Indexer {indexer!r} already registered.")
        self.indexers.append(indexer)
        logger.debug(f"[objects] num"
                     f"of registered_indexes={len(self.indexers)}")

    def build(self, indexer: IIndexerAdapter,
              payload: List[IndexPayload]) -> None:
        """Delegates chunk indexing to target indexer adapter."""
        indexer.index(payload)

    def store(self, indexer: IIndexerAdapter) -> None:
        """Persists indexer state to disk if supported."""
        if isinstance(indexer, Savable):
            indexer.save()

    def shutdown(self, indexer: IIndexerAdapter) -> None:
        """Releases underlying indexer database handles/resources cleanly."""
        if isinstance(indexer, Closable):
            indexer.close()

    @error_contextualizer(stage="ingestion",
                          operation="mng_exec",
                          custom_exception=IngestionError)
    def run_ingestion(self,
                      doc_list: List[RawDocument],
                      show_progress: bool = True) -> List[IndexPayload]:
        """Loads files, drives single-doc processing loop,
        and indexes globally."""
        if not doc_list:
            raise DocumentSourceNotFoundError("No list of documents or empty.")
        chunked_corpus: List[IndexPayload] = []
        if not self.doc_processor:
            raise IngestionError("FATAL: Unable to define document processor.")
        chunked_corpus = self.doc_processor.process_corpus(doc_list)
        if not chunked_corpus:
            raise EmptyCorpusError(
                "Ingestion yielded 0 structural"
                f"chunks from target path: '{self.source_dir}'"
            )
        # Indexing & Storage
        with logging_redirect_tqdm():
            for indexer in tqdm(
                self.indexers,
                total=len(self.indexers),
                desc="Building and storing into indexers",
                unit='indexer',
                disable=not show_progress,
                ncols=100,
                bar_format=("{desc}: {percentage:3.0f}%|{bar}| "
                            "{n_fmt}/{total_fmt} [{elapsed}<{remaining}, "
                            "{rate_fmt}]"),
                leave=True,
            ):
                self.build(indexer, chunked_corpus)
                self.store(indexer)
        return chunked_corpus

    @error_contextualizer(stage="retrieval",
                          operation="mng_exec",
                          custom_exception=EnsembleRetrievalError)
    def indexes_retrieve(self,
                         question: list[str],
                         config: ValidRetrievalConfig
                         ) -> List[List[QueryResult]]:
        """Queries every registered retriever polymorphically
        and applies RRF fusion."""
        if self._ensemble_retriever is None:
            self._ensemble_retriever = EnsembleRetrieverAdapter(
                        config=config)
        return self._ensemble_retriever.execute_search_and_rr(
                                            question=question,
                                            retrievers=cast(
                                                List[IRetriever],
                                                self.indexers
                                                ),
                                            use_ce=config.ce_use
                                            )

    def close_indexers(self) -> None:
        """Flushes and shuts down all registered indexers."""
        for indexer in self.indexers:
            self.shutdown(indexer)
