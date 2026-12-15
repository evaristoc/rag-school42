import os
import traceback
import logging
import json
import uuid
from pathlib import Path
from typing import Any, List, Optional, Dict, cast
from pydantic import ValidationError
from src.errors.base_errors import ErrorContext
from src.errors.domain_errors import (
                                  AppConfigurationError,
                                  DocumentSourceNotFoundError,
                                  DatasetParseError,
                                  DatasetError,)
from src.errors.context_decorator import error_contextualizer
from src.config.console import console
from src.domain.contracts.validation.valid_inputfolder import (
                                            ValidAppEntriesConfig)
from src.domain.contracts.dtos.minimal_source_dto import MinimalSource
from src.domain.contracts.dtos.query_result_dto import QueryResult
from src.domain.contracts.dtos.raw_document_dto import RawDocument
from src.domain.contracts.dtos.index_payload_dto import IndexPayload
from src.domain.contracts.dtos.dataset_inputs_dtos import (
                                            UnansweredQuestion,
                                            RagDataset,
                                            RawDatasetDict)
from src.domain.contracts.dtos.dataset_results_dtos import (
                                            MinimalAnswer,
                                            MinimalSearchResults,
                                            StudentSearchResults,
                                            StudentSearchResultsAndAnswer)
from src.infrastructure.pipeline.ingestors.doc_loader_adapter import (
                                            DocumentLoader)


logger = logging.getLogger(__name__)

RESULTS = StudentSearchResults | StudentSearchResultsAndAnswer


class DataProcessor:
    """Stateless transformation layer middleware for converting pipeline
    outputs into strict DTOs."""

    @staticmethod
    def load_directory(
                       source_dir: str,
                       max_depth: Optional[int] = None
                       ) -> List[RawDocument]:
        return DocumentLoader()\
              .load_directory(source_dir, max_depth)

    @staticmethod
    def create_question(
        query: str,
    ) -> RagDataset:
        """Create the retrieval input for a single question."""
        question: UnansweredQuestion = (
            DataProcessor.create_unanswered_question(
                question=query,
                question_id=str(uuid.uuid4()),
            )
        )
        return RagDataset(rag_questions=[question])

    @staticmethod
    def qrlist_to_mslist(
        qrlist: List[QueryResult]
    ) -> List[MinimalSource]:
        return [
            MinimalSource(
                **qr.model_dump()
            )
            for qr in qrlist
        ]

    @staticmethod
    def create_search_results(
        q: str,
        mss: List[MinimalSource],
        id: str
    ) -> MinimalSearchResults:
        """Transforms query text and minimal sources into an immutable
        MinimalSearchResults DTO."""
        try:
            return MinimalSearchResults(
                question=q,
                question_id=id,
                retrieved_sources=mss
            )
        except ValidationError:
            raise
        except Exception:
            raise

    @staticmethod
    def create_student_search_results(
        msrs: List[MinimalSearchResults],
        k: int
    ) -> StudentSearchResults:
        """Transforms query text and minimal sources into an immutable
        MinimalSearchResults DTO."""
        try:
            return StudentSearchResults(k=k, search_results=msrs)
        except ValidationError:
            raise
        except Exception:
            raise

    @staticmethod
    def create_answer(a: str,
                      msr: MinimalSearchResults) -> MinimalAnswer:
        """Transforms search results and answer text into
        an immutable MinimalAnswer DTO."""
        try:
            msr_dict = msr.model_dump()
            logger.debug("[objects] msr dictionary :"
                         f"{msr_dict['retrieved_sources']}")
            rss_dicts = msr_dict["retrieved_sources"]
            fci_k = "first_character_index"
            lci_k = "last_character_index"
            return MinimalAnswer(question_id=msr_dict["question_id"],
                                 question=msr_dict["question"],
                                 retrieved_sources=[MinimalSource(
                                     file_path=qr["file_path"],
                                     first_character_index=qr[fci_k],
                                     last_character_index=qr[lci_k])
                                     for qr in rss_dicts],
                                 answer=a)
        except ValidationError:
            raise
        except Exception:
            raise

    @staticmethod
    def create_unanswered_question(question: str,
                                   question_id: str) -> UnansweredQuestion:
        """Transforms raw question data into an UnansweredQuestion DTO."""
        try:
            return UnansweredQuestion(question_id=question_id,
                                      question=question)
        except ValidationError:
            raise
        except Exception:
            raise

    @staticmethod
    def cast_msrqr_to_msrms(
            msr: MinimalSearchResults) -> MinimalSearchResults:
        """Transforms raw question data into an UnansweredQuestion DTO."""
        try:
            minimal_sources = [MinimalSource.model_validate(r.model_dump())
                               for r in msr.retrieved_sources]
            return msr.model_copy(
                update={"retrieved_sources": minimal_sources})
        except ValidationError:
            raise
        except Exception:
            raise

    @staticmethod
    def update_ssr(
            ssr: StudentSearchResultsAndAnswer | StudentSearchResults
            ) -> StudentSearchResultsAndAnswer | StudentSearchResults:
        """Transforms raw question data into an UnansweredQuestion DTO."""
        try:
            return ssr.model_copy(
                update={
                    "search_results": [DataProcessor.cast_msrqr_to_msrms(msr)
                                       for msr in ssr.search_results],
                        })
        except ValidationError:
            raise
        except Exception:
            raise

    @staticmethod
    def mount_ragdataset(raw_data: RawDatasetDict) -> RagDataset:
        """
        Takes the raw dictionary, transforms it into the structured
        RagDataset locally, and runs the execution loop.
        """
        try:
            return RagDataset.model_validate(raw_data)
        except ValidationError:
            raise
        except Exception:
            raise

    @staticmethod
    def mount_ssr(raw_data: RawDatasetDict) -> StudentSearchResults:
        """
        Takes the raw dictionary, transforms it into the structured
        RagDataset locally, and runs the execution loop.
        """
        try:
            return StudentSearchResults.model_validate(raw_data)
        except ValidationError:
            raise

    @staticmethod
    def report_minimalsources(ssr: StudentSearchResults) -> None:
        """Reports search sources to the terminal or logs
        without maintaining state."""
        if not ssr:
            console.print("[bold cyan]No results found.[/bold cyan]")
            return
        console.print("\n[bold blue]-- questions and searches --[/bold blue]")
        for i, msrs in enumerate(ssr.search_results, 1):
            console.print(f"[blue]Question: [bold]{msrs.question}"
                          "[/bold][/blue]")
            for j, mss in enumerate(msrs.retrieved_sources):
                console.print(f"[{i},{j}] Score: {mss.file_path} "
                              f"[{mss.first_character_index}:"
                              f"{mss.last_character_index}]", markup=False)

    @staticmethod
    def report_answer(
            results: StudentSearchResultsAndAnswer
            ) -> None:
        console.print("[bold blue]\n-- questions and answers --[/bold blue]")
        for msr in results.search_results:
            console.print(f"[blue]Question: [bold]{msr.question}[/bold][/blue]"
                          f"\n[blue]Generated Answer:\n[bold]{msr.answer}"
                          "[/bold][/blue]\n\n")

    @staticmethod
    def debug_summary_chunks(chunks: List[IndexPayload]) -> None:
        # TODO below move to logger / data handler
        for idx, chunk in enumerate(chunks[:3]):
            logger.debug(
                "[objects] Chunk [%d] ID: %s | Source: %s",
                idx,
                chunk.chunk_id,
                chunk.metadata.get("source_file"),
            )

    @classmethod
    @error_contextualizer(
        stage="assembling_contract_validation",
        operation="validate_entries",
    )
    def resolve_and_validate(cls, **kwargs: Any) -> ValidAppEntriesConfig:
        payload: dict[str, Any] = {}
        # Discover all submodels and their fields
        submodels: dict[str, Any] = {}
        for model_name, field_info\
                in ValidAppEntriesConfig.model_fields.items():
            sub_model = field_info.annotation
            if sub_model is not None and hasattr(sub_model, "model_fields"):
                submodels[model_name] = sub_model.model_fields
        # Count how many submodels contain each field
        field_occurrences: dict[str, int] = {}
        for fields in submodels.values():
            for field_name in fields:
                field_occurrences[field_name] = (
                    field_occurrences.get(field_name, 0) + 1
                )
        # Resolve each submodel
        for model_name, fields in submodels.items():
            submodel_payload = {}
            for field_name in fields:
                if field_occurrences[field_name] > 1:
                    # Ambiguous → identity is required
                    input_name = f"{model_name.lower()}_{field_name.lower()}"
                else:
                    # Unique → generic name
                    input_name = field_name
                val = kwargs.get(input_name)
                if val is None:
                    val = os.getenv(input_name.upper())
                if val is not None:
                    submodel_payload[field_name] = val
            if submodel_payload:
                payload[model_name] = submodel_payload
        try:
            return ValidAppEntriesConfig(**payload)
        except Exception as err:
            raise AppConfigurationError(
                f"CLI Parameter Contract Failure: {err}",
            ) from err

    @error_contextualizer(stage="batch_evaluation",
                          operation="load_dataset")
    @staticmethod
    def load_dataset(valid_path: str) -> RawDatasetDict:
        """
        Loads JSON dataset.
        """
        try:
            with open(valid_path, "r", encoding="utf-8") as f:
                return cast(RawDatasetDict, json.load(f))
        except (json.JSONDecodeError, KeyError) as err:
            raise DatasetParseError(
                f"Dataset JSON formatting error: {err}",
            ) from err
        except Exception as err:
            raise DatasetError(
                f"An unclassifed error was found when loading dataset: {err}",
            ) from err

    @error_contextualizer(stage="end_cycle",
                          operation="dump_results")
    @staticmethod
    def dump_dataset(data: RESULTS,
                     valid_dir: str,
                     valid_filename: str) -> None:
        """
        Dump JSON result.
        """
        try:
            with open(Path(valid_dir) / valid_filename,
                      "w",
                      encoding="utf-8") as f:
                f.write(data.model_dump_json(indent=2))
        except (json.JSONDecodeError, KeyError) as err:
            raise DatasetParseError(
                f"Dataset JSON formatting error: {err}",
            ) from err
        except Exception as err:
            error_details = traceback.format_exc()
            logger.debug(f"{err}  --- {error_details}", exc_info=True)
            raise DatasetError(
                f"An unclassifed error was found when loading dataset: {err}",
            ) from err

    @staticmethod
    def validate_dir(dir: str, msg: str, stg: str, opr: str) -> None:
        """Raw check verifying directory existence and contents."""
        _path = Path(dir)
        if not _path.exists() or not any(_path.iterdir()):
            raise DocumentSourceNotFoundError(
                f"{msg} dir does not exist or contains no artifacts: '{dir}'.",
                errcontext=ErrorContext(
                    stage=stg,
                    operation=opr,)
            )

    @staticmethod
    def create_dir(outdir: str, scope: Optional[str] = None) -> None:
        fulldir: Path = Path()
        if scope is not None:
            fulldir = Path(outdir) / scope
            Path(fulldir).parent.mkdir(parents=True, exist_ok=True)
        else:
            Path(outdir).parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def compute_recall_at_k(
            ground_truth_answers: RagDataset,
            student_answers: StudentSearchResults,
            k: Optional[int] = None
            ) -> Dict[str, Dict[str, Any]]:
        """
        Evaluates student answers against ground truth
        using direct set intersection on frozen, hashable Pydantic objects.
        """
        # Transform lists into dictionaries with question_id as keys
        student_dict = {msr.question_id: msr
                        for msr in student_answers.search_results
                        if hasattr(msr, "question_id")}
        gt_dict = {gt.question_id: gt
                   for gt in ground_truth_answers.rag_questions
                   if hasattr(gt, "question_id")}
        # Validate keys: All student keys must be present in ground truth
        extra_keys = set(student_dict.keys()) - set(gt_dict.keys())
        if extra_keys:
            raise ValueError("Error: Student results contain question_ids not "
                             f"found in ground truth: {extra_keys}")
        evaluation_report: Dict[str, Dict[str, Any]] = {}
        for q_id, student_ans in student_dict.items():
            gt_ans = gt_dict[q_id]
            # Compare text answers (Tracked if different, not an error)
            student_text = getattr(student_ans, "answer", "").strip()
            gt_text = getattr(gt_ans, "answer", "").strip()
            answer_matches = (student_text.lower() == gt_text.lower())
            # Extract sources
            gt_sources = getattr(gt_ans, "sources", [])
            student_sources = getattr(student_ans,
                                      "retrieved_sources",
                                      [])
            if k is not None:
                student_sources = student_sources[:k]
            # Moulinette-style character overlap scoring
            found_indices = set()
            if gt_sources:
                for idx, truth_source in enumerate(gt_sources):
                    t_path = getattr(truth_source, "file_path", None)
                    t_start = getattr(truth_source,
                                      "first_character_index",
                                      getattr(truth_source,
                                              "start_character_index", 0))
                    t_end = getattr(truth_source,
                                    "last_character_index",
                                    getattr(truth_source,
                                            "end_character_index", 0))
                    t_len = t_end - t_start
                    if t_len <= 0:
                        raise Exception
                    for student_source in student_sources:
                        s_path = getattr(student_source, "file_path", None)
                        if s_path is None:
                            raise Exception
                        # File paths must match
                        if t_path != s_path:
                            continue
                        s_start = getattr(student_source,
                                          "first_character_index",
                                          getattr(student_source,
                                                  "start_character_index", 0))
                        s_end = getattr(student_source,
                                        "last_character_index",
                                        getattr(student_source,
                                                "end_character_index", 0))
                        # Calculate intersection
                        overlap_start = max(t_start, s_start)
                        overlap_end = min(t_end, s_end)
                        len_overlap = max(0, overlap_end - overlap_start)
                        # Check if overlap ratio is >= 5%
                        ratio = len_overlap / t_len
                        if ratio >= 0.05:
                            found_indices.add(idx)
                            break  # Found a truth source, move to next
            recall_score = len(found_indices) / len(gt_sources)\
                if gt_sources else 0.0
            fully_recalled = len(found_indices) == len(gt_sources)\
                if gt_sources else False
            # Full evaluation package per question_id
            evaluation_report[q_id] = {
                "answer_status": {
                    "match": answer_matches,
                    "student_answer": student_text,
                    "ground_truth_answer": gt_text,
                },
                "recall_status": {
                    "score": recall_score,
                    "fully_recalled": fully_recalled,
                    "expected_count": len(gt_sources),
                    "matched_count": len(found_indices)
                }
            }
        return evaluation_report
