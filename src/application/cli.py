import traceback
import logging
from pathlib import Path
from typing import Optional, cast
from src.config.console import console
from src.errors.base_errors import AppError
from src.errors.error_handler import ErrorHandler
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
                                            ValidAppEntriesConfig)
from src.domain.contracts.dtos.dataset_inputs_dtos import RagDataset
from src.domain.contracts.dtos.dataset_results_dtos import (
                                            StudentSearchResults,
                                            StudentSearchResultsAndAnswer)
from src.application.assembler import PipelineAssembler
from src.application.data_processor import DataProcessor
from src.infrastructure.pipeline.clients.ollama_healthchecker import (
                                            OllamaHealthChecker)

logger = logging.getLogger(__name__)


class AppCLI:
    """Unified presentation adapter for application pipelines."""

    # ------------------------------------------------------------------
    # Ingestion pipeline
    # ------------------------------------------------------------------

    @error_contextualizer(stage="indexation", operation="UNKNOWN")
    def index(
        self,
        max_chunk_size: Optional[int] = None,
    ) -> None:
        """Ingest raw data and build indexes."""
        console.print(
            "[bold cyan]▶ INGESTION PIPELINE RUN[/bold cyan]"
        )
        from src.application.ingestion_pipeline_runner import (
            IngestionPipelineRunner,
        )
        runner: Optional[IngestionPipelineRunner] = None
        try:
            logger.info(
                "[START]>>> Assembling ingestion pipeline components... <<<"
            )
            config: ValidAppEntriesConfig = (
                DataProcessor.resolve_and_validate(
                    cod_chunk_size=max_chunk_size,
                    doc_chunk_size=max_chunk_size,
                )
            )
            runner = IngestionPipelineRunner()
            assembler = PipelineAssembler(config)
            runner.manager = assembler.assemble_ingestion()
            logger.info(
                "[SUCCESS] >>> Assembling completed."
            )
            logger.info(
                "[START]>>> About to start ingestion execution... <<<"
            )
            raw_docs = DataProcessor.load_directory(
                str(config.dbdirs.source_dir),
                config.cod.max_depth)
            # TODO make a summary of raw docs here
            payloads = runner.execute(raw_docs)
            DataProcessor.debug_summary_chunks(payloads)
            DataProcessor.validate_dir(
                str(config.dbdirs.storage_dir),
                "Database",
                "ingestion",
                "valid_db_dir",
            )
            console.print(
                "\n[bold green]✔ All Done.[/bold green]"
            )
        except AppError as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)
        except Exception as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)
        finally:
            if runner is not None and runner.manager is not None:
                try:
                    logger.info(
                        "[END]>>> Closing indexer resources... <<<"
                    )
                    runner.manager.close_indexers()
                except Exception as err:
                    logger.error(
                        "Failed to close indexers cleanly: %s",
                        err,
                        exc_info=True,
                    )

    # ------------------------------------------------------------------
    # Retrieval pipeline
    # ------------------------------------------------------------------

    def _run_retrieval(
        self,
        uragdataset: RagDataset,
        config: ValidAppEntriesConfig,
        assembler: PipelineAssembler
    ) -> StudentSearchResults:
        """
        Assemble and execute the retrieval pipeline.

        Returns the retrieval output together with the assembler and
        manager required by callers that need to continue the workflow.
        """
        from src.application.search_pipeline_runner import (
            SearchPipelineRunner,
        )
        logger.info(
            "[START]>>> Assembling retrieval pipeline components... <<<"
        )
        runner = SearchPipelineRunner()
        runner.manager = assembler.assemble_retrieval()
        logger.info(
            "[SUCCESS] >>> Retrieval assembly completed."
        )
        try:
            logger.info(
                "[START]>>> About to start retrieval execution... <<<"
            )
            ssr: StudentSearchResults = runner.execute(
                uragdataset=uragdataset,
                config=config.retrievers,
            )
            logger.info(
                "[SUCCESS] >>> Retrieval pipeline execution finished cleanly."
            )
            return ssr
        finally:
            logger.info(
                "[END]>>> Closing retrieval resources... <<<"
            )
            if runner is not None and runner.manager is not None:
                runner.manager.close_indexers()

    # ------------------------------------------------------------------
    # Generation pipeline
    # ------------------------------------------------------------------

    def _run_generation(
        self,
        ssr: StudentSearchResults,
        assembler: PipelineAssembler,
    ) -> StudentSearchResultsAndAnswer:
        """
        Execute the generation pipeline over already retrieved results.

        Retrieval resources are deliberately not involved here.
        """
        from src.application.answer_pipeline_runner import (
            AnswerPipelineRunner,
        )
        logger.info(
            "[START]>>> Assembling generation pipeline components... <<<"
        )
        runner = AnswerPipelineRunner()
        runner.generator = assembler.assemble_answer()
        logger.info(
            "[SUCCESS] >>> Generation assembly completed."
        )
        logger.info(
            "[START]>>> About to start generation execution... <<<"
        )
        ssraa: StudentSearchResultsAndAnswer = runner.execute(ssr)
        logger.info(
            "[SUCCESS] >>> Generation pipeline execution finished cleanly."
        )
        return ssraa

    # ------------------------------------------------------------------
    # Search pipeline
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
        k: Optional[int] = None,
    ) -> None:
        """Execute retrieval for a single question."""
        console.print(
            "[bold cyan]▶ SEARCH PIPELINE RUN[/bold cyan]"
        )
        try:
            config: ValidAppEntriesConfig = (
                DataProcessor.resolve_and_validate(k=k)
            )
            DataProcessor.validate_dir(
                str(config.dbdirs.storage_dir),
                "Database",
                "retrieval",
                "valid_db_dir",
            )
            uragdataset = DataProcessor.create_question(query)
            ssr = self._run_retrieval(
                uragdataset=uragdataset,
                config=config,
                assembler=PipelineAssembler(config)
            )
            DataProcessor.update_ssr(ssr)
            DataProcessor.report_minimalsources(ssr=ssr)
            console.print(
                "\n[bold green]✔ All Done.[/bold green]"
            )
        except AppError as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)
        except Exception as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)

    # ------------------------------------------------------------------
    # Answer pipeline
    # ------------------------------------------------------------------

    def answer(
        self,
        query: str,
        k: Optional[int] = None,
    ) -> None:
        """
        Execute retrieval followed by generation for a single question.

        Retrieval produces the structure consumed by generation.
        Retrieval resources are closed before generation starts.
        """
        console.print(
            "[bold cyan]▶ ANSWER PIPELINE RUN[/bold cyan]"
        )
        try:
            config: ValidAppEntriesConfig = (
                DataProcessor.resolve_and_validate(k=k)
            )
            DataProcessor.validate_dir(
                str(config.dbdirs.storage_dir),
                "Database",
                "retrieval",
                "valid_db_dir",
            )
            uragdataset = DataProcessor.create_question(query)
            assembler = PipelineAssembler(config)
            ssr = self._run_retrieval(
                uragdataset=uragdataset,
                config=config,
                assembler=assembler
            )
            ollama_serve = OllamaHealthChecker(config.generators)
            with ollama_serve.managed_ollama_server():
                ssraa = self._run_generation(
                    ssr=ssr,
                    assembler=assembler,
                )
            new_ssraa = DataProcessor.update_ssr(
                ssraa
            )
            DataProcessor.report_minimalsources(ssr=ssr)
            DataProcessor.report_answer(
                cast(StudentSearchResultsAndAnswer, new_ssraa))
            console.print(
                "\n[bold green]✔ All Done.[/bold green]"
            )
        except AppError as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)
        except Exception as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)

    # ------------------------------------------------------------------
    # Dataset retrieval pipeline
    # ------------------------------------------------------------------

    def search_dataset(
        self,
        k: Optional[int] = None,
        dataset_path: Optional[str] = None,
        save_directory: Optional[str] = None,
    ) -> None:
        """Run retrieval over an unanswered-question dataset."""
        console.print(
            "[bold cyan]▶ SEARCH DATASET PIPELINE RUN[/bold cyan]"
        )
        try:
            config: ValidAppEntriesConfig = (
                DataProcessor.resolve_and_validate(
                    k=k,
                    dataset_path_u=dataset_path,
                    save_directory_u=save_directory,
                )
            )
            raw_data = DataProcessor.load_dataset(
                str(config.datasetdirs.dataset_path_u)
            )
            if (not isinstance(raw_data, dict)
                    or not raw_data.get("rag_questions")):
                raise AppError("ERROR: The dataset is empty.")
            uragdataset = DataProcessor.mount_ragdataset(
                raw_data
            )
            assembler = PipelineAssembler(config)
            ssr = self._run_retrieval(
                uragdataset=uragdataset,
                config=config,
                assembler=assembler
            )
            if ssr.search_results == []:
                raise AppError("ERROR: We could not provide a meaningful "
                               "search.")
            new_ssr = DataProcessor.update_ssr(ssr)
            DataProcessor.create_dir(
                str(config.datasetdirs.save_directory_u),
                scope="UnansweredQuestions",
            )
            DataProcessor.dump_dataset(
                new_ssr,
                str(config.datasetdirs.save_directory_u),
                Path(
                    str(config.datasetdirs.dataset_path_u)
                ).name,
            )
            console.print(
                "[green]✔ All Done![/green]"
            )
        except AppError as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)
        except Exception as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)

    # ------------------------------------------------------------------
    # Dataset generation pipeline
    # ------------------------------------------------------------------

    def answer_dataset(
        self,
        student_search_results_path: Optional[str] = None,
        save_directory: Optional[str] = None,
    ) -> None:
        """
        Run generation over existing student search results.

        Retrieval is not executed here. DataProcessor loads and validates
        the previously produced retrieval output.
        """
        console.print(
            "[bold cyan]▶ ANSWER DATASET PIPELINE RUN[/bold cyan]"
        )
        try:
            config: ValidAppEntriesConfig = (
                DataProcessor.resolve_and_validate(
                    dataset_path_a=student_search_results_path,
                    save_directory_a=save_directory,
                )
            )
            raw_data = DataProcessor.load_dataset(
                str(config.datasetdirs.dataset_path_a)
            )
            if (not isinstance(raw_data, dict)
                    or not raw_data.get("search_results")):
                raise AppError("ERROR: The dataset is empty.")
            ssr = DataProcessor.mount_ssr(raw_data)
            # DataProcessor is responsible for loading the existing
            # retrieval output and converting it to the structure expected
            # by the generation workflow.
            assembler = PipelineAssembler(config)
            ollama_serve = OllamaHealthChecker(config.generators)
            with ollama_serve.managed_ollama_server():
                ssraa = self._run_generation(
                    ssr=ssr,
                    assembler=assembler,
                )
            if ssraa.search_results == []:
                raise AppError("ERROR: We could not provide a meaningful "
                               "search.")
            new_ssraa = DataProcessor.update_ssr(
                ssraa
            )
            DataProcessor.create_dir(
                str(config.datasetdirs.save_directory_a),
                scope="AnsweredQuestions",
            )
            DataProcessor.dump_dataset(
                new_ssraa,
                str(config.datasetdirs.save_directory_a),
                Path(
                    str(config.datasetdirs.dataset_path_a)
                ).name,
            )
            console.print(
                "\n[bold green]✔ All Done.[/bold green]"
            )
        except AppError as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)
        except Exception as err:
            error_details = traceback.format_exc()
            logger.debug(
                f"{err} --- {error_details}",
                exc_info=True,
            )
            ErrorHandler.handle(err, fatal=True)

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------

    def evaluate(
        self,
        student_search_results_path: Optional[str] = None,
        dataset_path: Optional[str] = None,
    ) -> None:
        """
        Evaluate student retrieval results against ground truth.

        DataProcessor owns file loading, validation and preparation of
        both datasets. This CLI method only orchestrates the evaluation.
        """
        console.print(
            "[bold cyan]▶ EVALUATION PIPELINE RUN[/bold cyan]"
        )
        try:
            config: ValidAppEntriesConfig = (
                DataProcessor.resolve_and_validate(
                    ground_truth=dataset_path,
                    student_results=student_search_results_path,
                )
            )
            ground_truth_raw = (
                DataProcessor.load_dataset(
                    str(config.datasetdirs.ground_truth)
                )
            )
            ground_truth = (
                 DataProcessor.mount_ragdataset(
                     ground_truth_raw
                 )
            )
            student_results_raw = (
                DataProcessor.load_dataset(
                    str(config.datasetdirs.student_results)
                )
            )
            student_results = (
                 DataProcessor.mount_ssr(
                     student_results_raw
                 )
            )
            for k in [1, 3, 5, 10]:
                if k > student_results.k:
                    break
                report = DataProcessor.compute_recall_at_k(ground_truth,
                                                           student_results,
                                                           k=k)
                avg_recall = sum(
                    [v['recall_status']['score']
                     for v in report.values()])
                avg_recall = avg_recall / len(ground_truth.rag_questions)
                console.print("\n[bold green]Recall@k="
                              f"{k}: {avg_recall:.3f}[/bold green]")
        except AppError as err:
            logger.exception(err)
            ErrorHandler.handle(err, fatal=True)
        except Exception as err:
            logger.exception(err)
            ErrorHandler.handle(err, fatal=True)
