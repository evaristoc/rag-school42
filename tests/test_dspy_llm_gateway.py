import pytest

from errors.domain_errors import (
    LanguageModelError,
    LanguageModelMiddlewareError,
    LanguageModelResponseError,
    LLMEngineConnectionError,
)
from infrastructure.pipeline.generators.dspy_llm_gateway import (
    DSPy_LanguageModel_Gateway,
)


# ---------------------------------------------------------------------------
# Test doubles
# ---------------------------------------------------------------------------


class FakeHealthChecker:
    """Fake health checker that records calls and optionally raises."""

    def __init__(self, error=None):
        self.error = error
        self.calls = 0

    def check_health(self):
        self.calls += 1

        if self.error is not None:
            raise self.error


class FakeLM:
    """Fake DSPy LM that records prompts and returns configured outputs."""

    def __init__(self, outputs=None, error=None):
        self.outputs = outputs if outputs is not None else []
        self.error = error
        self.prompts = []

    def __call__(self, prompt):
        self.prompts.append(prompt)

        if self.error is not None:
            raise self.error

        return self.outputs


# ---------------------------------------------------------------------------
# Construction / configuration
# ---------------------------------------------------------------------------


def test_default_model_and_api_configuration():
    """Verify documented default model and API endpoint."""
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(),
    )

    assert gateway.model_name == "ollama/qwen3:0.6b"
    assert gateway.api_base == "http://localhost:11434"


def test_custom_model_and_api_configuration():
    """Verify custom model and API configuration are preserved."""
    gateway = DSPy_LanguageModel_Gateway(
        model_name="ollama/custom-model",
        api_base="http://custom-host:12345",
        health_checker=FakeHealthChecker(),
        lm=FakeLM(),
    )

    assert gateway.model_name == "ollama/custom-model"
    assert gateway.api_base == "http://custom-host:12345"


def test_default_health_checker_is_created(monkeypatch):
    """Verify a health checker is created when none is injected."""
    created = {}

    class FakeHealthChecker:
        def __init__(self, api_base):
            created["api_base"] = api_base

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_llm_gateway.OllamaHealthChecker",
        FakeHealthChecker,
    )

    gateway = DSPy_LanguageModel_Gateway(
        api_base="http://custom-host:12345",
        lm=FakeLM(),
    )

    assert isinstance(gateway._health_checker, FakeHealthChecker)
    assert created["api_base"] == "http://custom-host:12345"


def test_injected_health_checker_is_used():
    """Verify the supplied health checker is used."""
    health_checker = FakeHealthChecker()

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=health_checker,
        lm=FakeLM(),
    )

    gateway.is_healthy()

    assert health_checker.calls == 1


def test_injected_lm_is_used():
    """Verify the supplied LM instance is used."""
    lm = FakeLM(outputs=["answer"])

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=lm,
    )

    result = gateway.request_completion("test prompt")

    assert result == "answer"
    assert lm.prompts == ["test prompt"]


def test_dspy_lm_is_created_when_no_lm_is_injected(monkeypatch):
    """Verify dspy.LM is constructed when no LM is injected."""
    created = {}

    class FakeDSPyLM:
        pass

    def fake_lm(model_name, api_base):
        created["model_name"] = model_name
        created["api_base"] = api_base
        return FakeDSPyLM()

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_llm_gateway.dspy.LM",
        fake_lm,
    )

    gateway = DSPy_LanguageModel_Gateway(
        model_name="ollama/test-model",
        api_base="http://test-host:11434",
        health_checker=FakeHealthChecker(),
    )

    assert isinstance(gateway._lm, FakeDSPyLM)
    assert created["model_name"] == "ollama/test-model"
    assert created["api_base"] == "http://test-host:11434"


# ---------------------------------------------------------------------------
# Underlying engine
# ---------------------------------------------------------------------------


def test_get_underlying_engine_returns_injected_lm():
    """Verify the injected LM is returned unchanged."""
    lm = FakeLM(outputs=["answer"])

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=lm,
    )

    assert gateway.get_underlying_engine() is lm


def test_get_underlying_engine_returns_created_dspy_lm(monkeypatch):
    """Verify the internally-created DSPy LM is returned unchanged."""
    created_lm = object()

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_llm_gateway.dspy.LM",
        lambda model_name, api_base: created_lm,
    )

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
    )

    assert gateway.get_underlying_engine() is created_lm


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


def test_is_healthy_returns_true_when_health_checker_succeeds():
    """Verify successful health checks return True."""
    health_checker = FakeHealthChecker()

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=health_checker,
        lm=FakeLM(),
    )

    assert gateway.is_healthy() is True
    assert health_checker.calls == 1


def test_is_healthy_propagates_language_model_error():
    """Verify existing LanguageModelError is propagated unchanged."""
    original_error = LanguageModelError("LLM unavailable")

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(error=original_error),
        lm=FakeLM(),
    )

    with pytest.raises(LanguageModelError) as exc_info:
        gateway.is_healthy()

    assert exc_info.value is original_error


# ---------------------------------------------------------------------------
# Completion - successful behavior
# ---------------------------------------------------------------------------


def test_request_completion_returns_first_lm_output():
    """Verify request_completion returns the first LM output."""
    lm = FakeLM(
        outputs=[
            "first answer",
            "second answer",
        ]
    )

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=lm,
    )

    assert gateway.request_completion("question") == "first answer"


def test_request_completion_passes_prompt_unchanged():
    """Verify request_completion passes the exact prompt to the LM."""
    prompt = "Answer using only the supplied context."

    lm = FakeLM(outputs=["answer"])

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=lm,
    )

    gateway.request_completion(prompt)

    assert lm.prompts == [prompt]


def test_request_completion_converts_non_string_output_to_string():
    """Verify non-string LM outputs are converted to str."""
    lm = FakeLM(outputs=[12345])

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=lm,
    )

    assert gateway.request_completion("question") == "12345"


# ---------------------------------------------------------------------------
# Completion - request validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "prompt",
    [
        "",
        " ",
        "   ",
        "\t",
        "\n",
        " \t\n ",
    ],
)
def test_request_completion_rejects_empty_or_whitespace_prompt(prompt):
    """Verify empty or whitespace-only prompts are rejected."""
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(outputs=["answer"]),
    )

    with pytest.raises(
        LanguageModelResponseError,
        match="prompt cannot be empty",
    ):
        gateway.request_completion(prompt)


# ---------------------------------------------------------------------------
# Completion - response validation
# ---------------------------------------------------------------------------


def test_request_completion_rejects_empty_output_list():
    """Verify an empty LM response is treated as a response error."""
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(outputs=[]),
    )

    with pytest.raises(
        LanguageModelResponseError,
        match="returned an empty output list",
    ):
        gateway.request_completion("question")


@pytest.mark.parametrize(
    "output",
    [
        "",
        " ",
        "   ",
        "\t",
        "\n",
        " \t\n ",
    ],
)
def test_request_completion_rejects_whitespace_only_first_output(output):
    """Verify whitespace-only first responses are rejected."""
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(outputs=[output]),
    )

    with pytest.raises(
        LanguageModelResponseError,
        match="whitespace-only response string",
    ):
        gateway.request_completion("question")


def test_request_completion_accepts_second_output_when_first_is_valid():
    """Verify only the first valid output is returned."""
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(
            outputs=[
                "valid first answer",
                "second answer",
            ]
        ),
    )

    assert gateway.request_completion("question") == "valid first answer"


# ---------------------------------------------------------------------------
# Completion - connection / infrastructure failures
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "original_error",
    [
        ConnectionError("connection refused"),
        TimeoutError("request timed out"),
        OSError("socket failure"),
    ],
)
def test_request_completion_wraps_connection_errors(original_error):
    """Verify network/host failures become LLMEngineConnectionError."""
    gateway = DSPy_LanguageModel_Gateway(
        api_base="http://test-host:11434",
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=original_error),
    )

    with pytest.raises(
        LLMEngineConnectionError,
        match="LLM server connection lost",
    ) as exc_info:
        gateway.request_completion("question")

    assert exc_info.value.__cause__ is original_error


def test_connection_error_identifies_configured_endpoint():
    """Verify connection errors contain the configured API endpoint."""
    api_base = "http://custom-host:9999"
    original_error = ConnectionError("connection refused")

    gateway = DSPy_LanguageModel_Gateway(
        api_base=api_base,
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=original_error),
    )

    with pytest.raises(LLMEngineConnectionError) as exc_info:
        gateway.request_completion("question")

    assert api_base in str(exc_info.value)


# ---------------------------------------------------------------------------
# Completion - DSPy/framework failures
# ---------------------------------------------------------------------------


def test_request_completion_wraps_unexpected_lm_exception():
    """Verify non-network LM failures become LanguageModelMiddlewareError."""
    original_error = RuntimeError("DSPy provider failed")

    gateway = DSPy_LanguageModel_Gateway(
        model_name="ollama/test-model",
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=original_error),
    )

    with pytest.raises(
        LanguageModelMiddlewareError,
        match="DSPy execution failed",
    ) as exc_info:
        gateway.request_completion("question")

    assert exc_info.value.__cause__ is original_error


def test_middleware_error_identifies_configured_model():
    """Verify middleware errors contain the configured model name."""
    model_name = "ollama/my-test-model"
    original_error = RuntimeError("framework failure")

    gateway = DSPy_LanguageModel_Gateway(
        model_name=model_name,
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=original_error),
    )

    with pytest.raises(LanguageModelMiddlewareError) as exc_info:
        gateway.request_completion("question")

    assert model_name in str(exc_info.value)


# ---------------------------------------------------------------------------
# Exception policy boundaries
# ---------------------------------------------------------------------------


def test_language_model_error_is_propagated_unchanged():
    """
    Verify an existing LanguageModelError is not reclassified as a
    middleware error.
    """
    original_error = LanguageModelError("known LLM failure")

    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=original_error),
    )

    with pytest.raises(LanguageModelError) as exc_info:
        gateway.request_completion("question")

    assert exc_info.value is original_error


def test_connection_errors_are_not_classified_as_middleware_errors():
    """
    Verify connection failures follow the dedicated connection-error policy
    rather than the generic middleware policy.
    """
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=ConnectionError("server unavailable")),
    )

    with pytest.raises(LLMEngineConnectionError):
        gateway.request_completion("question")


def test_timeout_errors_are_not_classified_as_middleware_errors():
    """Verify timeout failures follow the connection-error policy."""
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=TimeoutError("timeout")),
    )

    with pytest.raises(LLMEngineConnectionError):
        gateway.request_completion("question")


def test_os_errors_are_not_classified_as_middleware_errors():
    """Verify OSError failures follow the connection-error policy."""
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(error=OSError("OS failure")),
    )

    with pytest.raises(LLMEngineConnectionError):
        gateway.request_completion("question")


def test_response_validation_error_is_not_wrapped_by_middleware():
    """
    Verify response validation occurs outside the middleware try/except.

    Therefore LanguageModelResponseError propagates directly.
    """
    gateway = DSPy_LanguageModel_Gateway(
        health_checker=FakeHealthChecker(),
        lm=FakeLM(outputs=[]),
    )

    with pytest.raises(LanguageModelResponseError):
        gateway.request_completion("question")
