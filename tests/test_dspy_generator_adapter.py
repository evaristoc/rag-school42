import pytest

from errors.domain_errors import (
    LanguageModelError,
    LanguageModelResponseError,
)
from infrastructure.pipeline.generators.dspy_generator_adapter import (
    DSPy_Generator_Adapter,
)


# ---------------------------------------------------------------------------
# Test doubles
# ---------------------------------------------------------------------------


class FakeChunk:
    def __init__(self, text):
        self.text = text


class FakeQueryResult:
    def __init__(self, text):
        self.chunk = FakeChunk(text)


class FakeLM:
    """Minimal fake underlying LM."""

    pass


class FakeGateway:
    """Fake LLM gateway that records access to the underlying engine."""

    def __init__(self):
        self.engine = FakeLM()
        self.get_engine_calls = 0

    def get_underlying_engine(self):
        self.get_engine_calls += 1
        return self.engine


class FakeResponse:
    def __init__(self, answer):
        self.answer = answer


# ---------------------------------------------------------------------------
# Generator construction
# ---------------------------------------------------------------------------


def test_generator_can_be_instantiated(monkeypatch):
    """Verify the generator can be constructed with an LLM gateway."""
    predictor = object()

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_generator_adapter.dspy.Predict",
        lambda signature: predictor,
    )

    gateway = FakeGateway()

    generator = DSPy_Generator_Adapter(gateway)

    assert generator.llm_gateway is gateway
    assert generator.predictor is predictor


# ---------------------------------------------------------------------------
# Successful generation
# ---------------------------------------------------------------------------


def test_generate_answer_returns_generated_answer(monkeypatch):
    """Verify a valid DSPy response produces the expected answer."""
    calls = {}

    class FakePredictor:
        def __call__(self, **kwargs):
            calls.update(kwargs)
            return FakeResponse("Generated answer")

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_generator_adapter.dspy.Predict",
        lambda signature: FakePredictor(),
    )

    gateway = FakeGateway()
    generator = DSPy_Generator_Adapter(gateway)

    context = [
        FakeQueryResult("First documentation chunk."),
        FakeQueryResult("Second documentation chunk."),
    ]

    result = generator.generate_answer(
        "What is the answer?",
        context,
    )

    assert result == "Generated answer"


def test_generate_answer_passes_query_to_predictor(monkeypatch):
    """Verify the original query reaches the DSPy predictor."""
    calls = {}

    class FakePredictor:
        def __call__(self, **kwargs):
            calls.update(kwargs)
            return FakeResponse("answer")

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_generator_adapter.dspy.Predict",
        lambda signature: FakePredictor(),
    )

    generator = DSPy_Generator_Adapter(FakeGateway())

    query = "What is the answer?"
    context = [FakeQueryResult("Documentation.")]

    generator.generate_answer(query, context)

    assert calls["query"] == query


def test_generate_answer_formats_context_for_predictor(monkeypatch):
    """Verify retrieved chunks are formatted and passed to DSPy."""
    calls = {}

    class FakePredictor:
        def __call__(self, **kwargs):
            calls.update(kwargs)
            return FakeResponse("answer")

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_generator_adapter.dspy.Predict",
        lambda signature: FakePredictor(),
    )

    generator = DSPy_Generator_Adapter(FakeGateway())

    context = [
        FakeQueryResult("First chunk."),
        FakeQueryResult("Second chunk."),
    ]

    generator.generate_answer("Question", context)

    assert calls["context"] == (
        "[1] First chunk.\n\n"
        "[2] Second chunk."
    )


def test_generate_answer_gets_underlying_engine_from_gateway(monkeypatch):
    """Verify generation obtains the LM through the gateway."""
    class FakePredictor:
        def __call__(self, **kwargs):
            return FakeResponse("answer")

    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_generator_adapter.dspy.Predict",
        lambda signature: FakePredictor(),
    )

    gateway = FakeGateway()
    generator = DSPy_Generator_Adapter(gateway)

    generator.generate_answer(
        "Question",
        [FakeQueryResult("Documentation.")],
    )

    assert gateway.get_engine_calls == 1


# ---------------------------------------------------------------------------
# Fail-fast validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query",
    [
        "",
        " ",
        "   ",
        "\t",
        "\n",
        " \t\n ",
    ],
)
def test_generate_answer_rejects_empty_or_whitespace_query(
    monkeypatch,
    query,
):
    """Verify empty or whitespace-only queries are rejected."""
    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_generator_adapter.dspy.Predict",
        lambda signature: object(),
    )

    generator = DSPy_Generator_Adapter(FakeGateway())

    with pytest.raises(
        LanguageModelResponseError,
        match="Generation query cannot be empty",
    ):
        generator.generate_answer(query, [FakeQueryResult("Documentation.")])


def test_generate_answer_rejects_empty_context(monkeypatch):
    """Verify an empty context list is rejected."""
    monkeypatch.setattr(
        "infrastructure.pipeline.generators.dspy_generator_adapter.dspy.Predict",
        lambda signature: object(),
    )

    generator = DSPy_Generator_Adapter(FakeGateway())

    with pytest.raises(
        LanguageModelResponseError,
        match="Context list for generation cannot be empty",
    ):
        generator.generate_answer("Question", [])
