"""
Application Use Case Service: Orchestrates search
retrieval via SearchPipelineRunner and LLM answer generation.
"""

import logging
from typing import List
from src.errors.domain_errors import (
                AppUnhandledException,
                LanguageModelGenerationError)
from src.errors.context_decorator import error_contextualizer
from src.application.pipeline_runner import PipelineRunner
from src.domain.contracts.dtos.dataset_results_dtos import (
                                            MinimalAnswer,
                                            StudentSearchResults,
                                            StudentSearchResultsAndAnswer)
from src.domain.ports.generators.generator_interface import IGenerator

logger = logging.getLogger(__name__)


class AnswerPipelineRunner(PipelineRunner):
    """Application Use Case Service: Orchestrates search
    retrieval via SearchPipelineRunner and LLM answer generation."""
    def __init__(self) -> None:
        """
        Initialize the AnswerPipelineRunner with a generator.

        Returns:
            None
        """
        super().__init__()
        self._generator: IGenerator | None = None

    @property
    def generator(self) -> IGenerator | None:
        """
        Get the current generator instance.

        Returns:
            IGenerator | None: The generator or None if not set.
        """
        return self._generator

    @generator.setter
    def generator(self, value: IGenerator) -> None:
        """
        Set the generator instance.

        Args:
            value (IGenerator): The generator to set.
        """
        self._generator = value

    @error_contextualizer(stage="pipeline_execution",
                          operation="answer_orchestration",
                          custom_exception=AppUnhandledException)
    def execute(self,
                ssr: StudentSearchResults) -> StudentSearchResultsAndAnswer:
        """
        Execute the answer orchestration pipeline.

        Args:
            ssr (StudentSearchResults): The search results input data.

        Returns:
            StudentSearchResultsAndAnswer: The resulting dataset containing
            answers.

        Raises:
            LanguageModelGenerationError: If no generator is defined.
        """
        answers: List[MinimalAnswer] = []
        if self.generator:
            for msr in ssr.search_results:
                answer = self.generator.generate_answer(
                        question=msr.question,
                        llm_context=msr.retrieved_sources
                    )
                if not answer:
                    answer = ""
                answer = str(answer)
                answers.append(
                    MinimalAnswer(
                        **msr.model_dump(),
                        answer=answer
                    )
                )
        else:
            raise LanguageModelGenerationError(
                "FATAL: Unable to define genetor."
            )
        return StudentSearchResultsAndAnswer(
            search_results=answers,
            k=ssr.k
        )
