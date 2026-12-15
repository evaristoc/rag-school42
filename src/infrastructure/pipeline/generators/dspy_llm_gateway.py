import logging
import dspy  # # type: ignore[import-untyped]
from typing import List, cast
from src.errors.base_errors import ErrorContext
from src.errors.domain_errors import (
    LanguageModelError,
    LanguageModelMiddlewareError,
    LanguageModelResponseError,
    LLMEngineConnectionError
)
from src.errors.context_decorator import error_contextualizer


logger = logging.getLogger(__name__)


class DSPy_LanguageModel_Gateway:
    """Infrastructure gateway acting as an architectural boundary between
    the domain and the external model server.
    Rationale for naming: 'Gateway' is chosen to reflect the Gateway pattern,
    signaling that this component serves as an intermediary translation layer
    for an external service. It encapsulates network transport, vendor protocol
    communication, and raw client calls, shielding the core domain from
    external service dependencies while mapping low-level network failures
    into domain exceptions.
    """

    def __init__(
        self,
        lm: dspy.LM
    ):
        self.lm = lm
        self.model_name = getattr(lm, "model_name", "dspy_model")

    @error_contextualizer(stage="generation", operation="request_completion")
    def request_completion(self, prompt: str) -> str:
        """Coordinates the end-to-end completion lifecycle by strictly
        separating request dispatch from response validation and handling.
        """
        errcontext: ErrorContext = {
            "source": self.model_name,
        }
        self._validate_request_prompt(prompt, errcontext)
        raw_outputs = self._dispatch_request(prompt, errcontext)
        return self._process_response_payload(raw_outputs, errcontext)

    def _validate_request_prompt(self,
                                 prompt: str,
                                 errcontext: ErrorContext) -> None:
        if not prompt or not prompt.strip():
            raise LanguageModelResponseError(
                "Generation prompt cannot be empty.",
                errcontext=errcontext
            )

    def _dispatch_request(self,
                          prompt: str,
                          errcontext: ErrorContext) -> List[str]:
        """Handles network transport and framework execution boundaries."""
        try:
            return cast(List[str], self.lm(prompt))
        # Preserve errors that already belong to the domain error hierarchy.
        except LanguageModelError:
            raise
        # Translate transport/infrastructure failures.
        except (ConnectionError, TimeoutError, OSError) as err:
            raise LLMEngineConnectionError(
                "LLM server connection lost at during completion request:"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(**errcontext),
            ) from err
        # Translate unexpected failures originating from DSPy/middleware.
        except Exception as err:
            raise LanguageModelMiddlewareError(
                f"DSPy execution failed for model '{self.model_name}':"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(**errcontext),
            ) from err

    def _process_response_payload(self,
                                  outputs: list,
                                  errcontext: ErrorContext) -> str:
        """Handles response evaluation,
        payload structural checks, and validation."""
        if not outputs:
            raise LanguageModelResponseError(
                f"Model '{self.model_name}' returned an empty output list",
                errcontext=ErrorContext(**errcontext,
                                        data={"response_state": "empty"})
            )
        first_output = outputs[0]
        if isinstance(first_output, str) and not first_output.strip():
            raise LanguageModelResponseError(
                f"Model '{self.model_name}' returned a whitespace-only "
                "response string",
                errcontext=ErrorContext(**errcontext,
                                        data={"response_state": "whitespace"})
            )
        return str(first_output)

    # def get_underlying_engine(self) -> dspy.LM:
    #     """Returns the internal dspy.LM instance safely
    #     through the public interface. For testing."""
    #     return self._lm
