import logging
import dspy  # # type: ignore[import-untyped]
from typing import Dict
from src.domain.contracts.validation.valid_inputfolder import (
                                            ValidAppEntriesConfig,
                                            ValidDocProcConfig)
from src.domain.ports.generators.generator_interface import IGenerator
from src.infrastructure.pipeline.generators.dspy_llm_gateway import (
                                            DSPy_LanguageModel_Gateway)
from src.infrastructure.pipeline.generators.dspy_generator_adapter import (
                                            DSPy_Generator_Adapter)
from src.infrastructure.pipeline.ingestors.chunking_strategies\
    .agnosticchunker_dispatcher import ChunkerService
from src.infrastructure.pipeline.ingestors.doc_processor_adapter import (
                                            LocalDocumentProcessor)
from src.infrastructure.pipeline.indexer_factory import GenericStoreFactory
from src.infrastructure.pipeline.pipelinemanager import PipelineManager


logger = logging.getLogger(__name__)


class PipelineAssembler:
    """
    Application Assembly Service.

    Converts execution parameters into a fully configured and wired
    PipelineManager instance.
    """
    def __init__(self, config: ValidAppEntriesConfig) -> None:
        """
        Initialize the PipelineAssembler with the given configuration.

        Args:
            config (ValidAppEntriesConfig): The configuration object
                 containing application entries and processing rules.
        """
        self.config = config

    def assemble_ingestion(self) -> PipelineManager:
        """
        Validate configuration boundaries and wire all processing, chunking,
        and indexer dependencies.

        Returns:
            PipelineManager: A fully wired manager for the ingestion process.
        """
        # Core Processing Component Wiring
        procsconfigs: Dict[str, ValidDocProcConfig] = {
            "cod": self.config.cod,
            "doc": self.config.doc
        }
        chunker_dispatcher = ChunkerService(procsconfigs)
        doc_processor = LocalDocumentProcessor(chunkers=chunker_dispatcher)
        manager = PipelineManager\
            .assemble_ingestion_manager(str(self.config.dbdirs.source_dir),
                                        doc_processor=doc_processor)
        self._register_stores(manager)
        return manager

    def assemble_retrieval(self) -> PipelineManager:
        """
        Assemble only the read-side retriever adapters for query execution.

        Returns:
            PipelineManager: A manager configured with retrieval capabilities
            and loaded indexers.
        """
        manager = PipelineManager.assemble_retrieval_manager()
        self._register_stores(manager)
        for indexer in manager.indexers:
            if hasattr(indexer, "load"):
                indexer.load()
        return manager

    def assemble_answer(self) -> IGenerator:
        """
        Assemble read-side retriever stores along with the LLM gateway and
        generator adapter.

        Returns:
            IGenerator: The assembled generator adapter for producing answers.
        """
        llm_engine_instance = dspy.LM(
            model=self.config.generators.llm_model,
            api_base=self.config.generators.api_base,
            api_key=self.config.generators.api_key,
            model_type=self.config.generators.model_type
            )
        llm_gateway = DSPy_LanguageModel_Gateway(lm=llm_engine_instance)
        generator_adapter = DSPy_Generator_Adapter(llm_gateway=llm_gateway)
        return generator_adapter

    def _register_stores(self,
                         manager: PipelineManager) -> None:
        """
        Shared private helper to wire indexers/retrievers cleanly to disk
        persistence.

        Args:
            manager (PipelineManager): The manager instance where stores will
            be registered.
        """
        factory = GenericStoreFactory()
        manager.register_indexer(factory.create("lexical",
                                                dbdirs=self.config.dbdirs,
                                                config=self.config.a,
                                                content_type="codepy"
                                                ))
        manager.register_indexer(factory.create("lexical",
                                                dbdirs=self.config.dbdirs,
                                                config=self.config.b,
                                                content_type="doc"))
        manager.register_indexer(factory.create("lexical",
                                                dbdirs=self.config.dbdirs,
                                                config=self.config.c,
                                                content_type="all"))
