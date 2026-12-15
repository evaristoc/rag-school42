import dspy

from infrastructure.pipeline.generators.dspy_generator_adapter import (
    RAGAnswerSignature,
)


def test_rag_answer_signature_is_dspy_signature():
    """Verify the signature is correctly defined as a DSPy Signature."""
    assert issubclass(RAGAnswerSignature, dspy.Signature)


def test_rag_answer_signature_has_expected_input_fields():
    """Verify context and query are declared as input fields."""
    assert set(RAGAnswerSignature.input_fields.keys()) == {
        "context",
        "query",
    }


def test_rag_answer_signature_has_expected_output_fields():
    """Verify answer is declared as an output field."""
    assert set(RAGAnswerSignature.output_fields.keys()) == {
        "answer",
    }


def test_rag_answer_signature_context_description():
    """Verify the context field description."""
    field = RAGAnswerSignature.fields["context"]

    assert field.json_schema_extra["desc"] == (
        "Retrieved documentation chunks"
    )


def test_rag_answer_signature_query_description():
    """Verify the query field description."""
    field = RAGAnswerSignature.fields["query"]

    # Update this string if your production signature uses a different
    # description for the query field.
    assert field.json_schema_extra["desc"] == "User input question"


def test_rag_answer_signature_answer_description():
    """Verify the answer field description."""
    field = RAGAnswerSignature.fields["answer"]

    print("rag desc : ", RAGAnswerSignature.fields["answer"].json_schema_extra["desc"])

    assert field.json_schema_extra["desc"] == (
        "Synthesized answer matching user intent"
    )


def test_rag_answer_signature_context_type():
    """Verify context is declared as a string."""
    assert RAGAnswerSignature.fields["context"].annotation is str


def test_rag_answer_signature_query_type():
    """Verify query is declared as a string."""
    assert RAGAnswerSignature.fields["query"].annotation is str


def test_rag_answer_signature_answer_type():
    """Verify answer is declared as a string."""
    assert RAGAnswerSignature.fields["answer"].annotation is str


def test_rag_answer_signature_input_output_direction():
    """
    Verify the complete input/output direction.

    context -> input
    query   -> input
    answer  -> output
    """
    assert "context" in RAGAnswerSignature.input_fields
    assert "query" in RAGAnswerSignature.input_fields
    assert "answer" in RAGAnswerSignature.output_fields

    assert "context" not in RAGAnswerSignature.output_fields
    assert "query" not in RAGAnswerSignature.output_fields
    assert "answer" not in RAGAnswerSignature.input_fields


# ---------------------------------------------------------------------------
# Intentionally NOT tested here
# ---------------------------------------------------------------------------
#
# Real DSPy/LLM communication:
#     -> Integration/component test.
#
# Answer grounding:
#     -> Behavior of the RAG generation component, not the signature.
#
# Factual correctness:
#     -> Model/evaluation concern.
#
# dspy.InputField() / dspy.OutputField():
#     -> DSPy's responsibility.
#
# Ollama availability:
#     -> Infrastructure/integration concern.
#
# The purpose of this test is only to verify our declared RAG signature
# contract.