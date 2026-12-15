import traceback
import logging
import dspy  # # type: ignore[import-untyped]
from dspy import Predict
from dspy.utils.exceptions import AdapterParseError
from src.config.console import console
from src.errors.base_errors import ErrorContext
from src.errors.domain_errors import (
    LanguageModelError,
    LanguageModelMiddlewareError,
    LanguageModelResponseError,
    DocumentProcessingError,
)
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.dtos.minimal_source_dto import MinimalSource
from src.domain.ports.generators.generator_interface import IGenerator
from src.infrastructure.pipeline.generators.dspy_llm_gateway import (
                                            DSPy_LanguageModel_Gateway)

logger = logging.getLogger(__name__)


class RAGAnswerSignature(dspy.Signature):
    """
    /no_think

    Answer the question using ONLY the context.
    If the answer is absent, say:
    "Not found in the provided context."
    Return ONLY valid JSON:
    {"answer": "..."}
    """
    llm_context: str = dspy.InputField(desc="Retrieved documentation chunks")
    question: str = dspy.InputField(desc="User input question")
    answer: str = dspy.OutputField(desc=("Synthesized answer matching user "
                                         "intent"))


class DSPy_Generator_Adapter(IGenerator):
    def __init__(self, llm_gateway: DSPy_LanguageModel_Gateway):
        self.llm_gateway = llm_gateway
        self._predictor = None

    @property
    def predictor(self) -> Predict:
        """Lazy-loads the DSPy predictor only when generation is
        actually triggered."""
        if self._predictor is None:
            logger.debug(">>> [TRACE] Lazy-loading DSPy Predictor"
                         "for generation...")
            self._predictor = dspy.Predict(RAGAnswerSignature)
        return self._predictor

    @error_contextualizer(stage="generation", operation="generate_answer")
    def generate_answer(self,
                        question: str,
                        llm_context: list[MinimalSource]) -> str:
        try:
            # Input Fail-Fast Validation
            if not question or not question.strip():
                raise LanguageModelResponseError(
                    "Generation query cannot be empty.",
                    errcontext=ErrorContext(
                        source=self.__class__.__name__,
                    )
                )
            if not llm_context:
                raise LanguageModelResponseError(
                    "LLM Context list for generation cannot be empty.",
                    errcontext=ErrorContext(
                        source=self.__class__.__name__,
                    )
                )
            formatted_llm_context = "\n\n".join(
                [f"[{i+1}] {self._find_docfragment(chunk)}"
                 for i, chunk in enumerate(llm_context) if chunk]
            )
            if not formatted_llm_context.strip():
                raise LanguageModelResponseError(
                    "Formatted llm context contains no valid text.",
                    errcontext=ErrorContext(
                        source=self.__class__.__name__,
                    )
                )
            try:
                with dspy.context(lm=self.llm_gateway.lm):
                    response = self.predictor(
                        llm_context=formatted_llm_context,
                        question=question,
                        # config={
                        #     "k": 1  # reduce number of docs to 1
                        # }
                        )
                    console.print(f"question '{question}' processed")
                    console.print(response)
            except (AdapterParseError, Exception) as err:
                error_type = type(err).__name__
                error_message = str(err)

                is_adapter_error = (
                    error_type == "AdapterParseError"
                    or (
                        "LM response cannot be serialized to a JSON object."
                        in error_message
                        or "Adapter JSONAdapter failed to parse the LM "
                        "response."
                        in error_message
                        or "Adapter XMLAdapter failed to parse the LM "
                        "response."
                        in error_message
                    )
                )

                if not is_adapter_error:
                    raise

                logger.warning(
                    "DSPy parsing failed. Returning fallback answer."
                )
                response = dspy.Prediction(
                    answer="I have trouble processing this information."
                )
                console.print(f"question '{question}' processed")
                console.print(response)
        except LanguageModelError:
            raise
        except Exception as err:
            # Trap DSPy internal execution crashes
            raise LanguageModelMiddlewareError(
                "DSPy prediction failed during answer generation:"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=self.__class__.__name__,
                    data={
                        "response_type": type(err).__name__,
                    }
                )
            ) from err

        # Output Payload Validation
        answer = getattr(response, "answer", None)
        if not answer or not str(answer).strip():
            logger.warning("DSPy generator produced an empty"
                           " or missing answer payload: "
                           f"\n\n-- {question} --\n\n{formatted_llm_context}")
        return str(answer)

    @error_contextualizer(stage="generation", operation="opening_doc_source")
    def _find_docfragment(self, qr: MinimalSource) -> str:
        """To find the document.
        NOTE: This had to be done here as a patch to comply
        with requirements."""
        try:
            with open(qr.file_path, 'r', encoding="utf-8") as f:
                return f.read()[qr.first_character_index:
                                qr.last_character_index]
        except (FileNotFoundError) as err:
            error_details = traceback.format_exc()
            logger.error(f"{err} - {error_details}", exc_info=True)
            raise DocumentProcessingError("Could not find this path: "
                                          f"{qr.file_path}") from err
