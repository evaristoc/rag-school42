import pytest

from errors.domain_errors import IndexerError, EnsembleRetrievalError
from domain.contracts.dtos.query_result_dto import QueryResult
from src.infrastructure.pipeline.retrievers.ensemble_retriever_adapter import (
    EnsembleRetrieverAdapter,
)
from tests.helpers.stubretriever import StubRetriever


@pytest.fixture
def sample_results():
    return [
        QueryResult(
            chunk_id="doc1",
            text="Python programming",
            score=1.0,
            metadata={"source": "doc1.md"},
        ),
        QueryResult(
            chunk_id="doc2",
            text="Machine learning",
            score=1.0,
            metadata={"source": "doc2.md"},
        ),
        QueryResult(
            chunk_id="doc3",
            text="Database indexing",
            score=1.0,
            metadata={"source": "doc3.md"},
        ),
    ]


@pytest.fixture
def stub_retriever(sample_results):
    return StubRetriever(predefined_results=sample_results)


def test_adapter_constructs(stub_retriever):
    """Verify the ensemble adapter can be constructed."""
    adapter = EnsembleRetrieverAdapter(
        retrievers=[stub_retriever]
    )

    assert adapter._optimizer is not None


def test_adapter_passes_retrievers_to_optimizer(stub_retriever):
    """Verify configured retrievers reach the domain optimizer."""
    adapter = EnsembleRetrieverAdapter(
        retrievers=[stub_retriever]
    )

    assert adapter._optimizer.retrievers == [stub_retriever]


def test_adapter_passes_weights_to_optimizer(stub_retriever):
    """Verify configured weights reach the domain optimizer."""
    weights = [0.7]

    adapter = EnsembleRetrieverAdapter(
        retrievers=[stub_retriever],
        weights=weights,
    )

    assert adapter._optimizer.weights == weights


def test_adapter_passes_rrf_k_to_optimizer(stub_retriever):
    """Verify configured RRF k reaches the domain optimizer."""
    adapter = EnsembleRetrieverAdapter(
        retrievers=[stub_retriever],
        rrf_k=42,
    )

    assert adapter._optimizer.rrf_k == 42


def test_retrieve_delegates_query_and_top_k(
    stub_retriever,
):
    """Verify query and top_k are delegated to the optimizer/retriever."""
    # NOTE:
    # The adapter receives top_k=2, but the optimizer intentionally requests
    # top_k * 2 from each underlying retriever to provide additional candidates
    # for RRF fusion. Therefore the stub retriever is expected to receive 4.

    adapter = EnsembleRetrieverAdapter(
        retrievers=[stub_retriever]
    )

    adapter.retrieve("python", top_k=2)

    assert stub_retriever.call_history == [
        {
            "query": "python",
            "top_k": 4,
        }
    ]


def test_retrieve_returns_query_results(
    stub_retriever,
    sample_results,
):
    """Verify retrieval returns QueryResult objects."""
    adapter = EnsembleRetrieverAdapter(
        retrievers=[stub_retriever]
    )

    results = adapter.retrieve("python", top_k=2)

    assert isinstance(results, list)
    assert all(isinstance(result, QueryResult) for result in results)


def test_indexer_error_propagates_unchanged(monkeypatch):
    """Verify known IndexerError is not translated by the adapter."""
    retriever = StubRetriever()
    adapter = EnsembleRetrieverAdapter(
        retrievers=[retriever]
    )

    original_error = IndexerError("index failure")

    def failing_retrieve(*args, **kwargs):
        raise original_error

    monkeypatch.setattr(
        adapter._optimizer,
        "retrieve_and_fuse",
        failing_retrieve,
    )

    with pytest.raises(IndexerError) as exc_info:
        adapter.retrieve("python", top_k=5)

    assert exc_info.value is original_error


def test_unexpected_error_is_wrapped(monkeypatch):
    """Verify unexpected failures become EnsembleRetrievalError."""
    retriever = StubRetriever()
    adapter = EnsembleRetrieverAdapter(
        retrievers=[retriever]
    )

    original_error = RuntimeError("unexpected failure")

    def failing_retrieve(*args, **kwargs):
        raise original_error

    monkeypatch.setattr(
        adapter._optimizer,
        "retrieve_and_fuse",
        failing_retrieve,
    )

    with pytest.raises(
        EnsembleRetrievalError,
        match="Ensemble retrieval execution failed",
    ):
        adapter.retrieve("python", top_k=5)


def test_unexpected_error_preserves_original_cause(monkeypatch):
    """Verify the original unexpected exception is preserved."""
    retriever = StubRetriever()
    adapter = EnsembleRetrieverAdapter(
        retrievers=[retriever]
    )

    original_error = RuntimeError("unexpected failure")

    def failing_retrieve(*args, **kwargs):
        raise original_error

    monkeypatch.setattr(
        adapter._optimizer,
        "retrieve_and_fuse",
        failing_retrieve,
    )

    with pytest.raises(EnsembleRetrievalError) as exc_info:
        adapter.retrieve("python", top_k=5)

    assert exc_info.value.__cause__ is original_error


def test_ensemble_error_contains_query(monkeypatch):
    """Verify the failing query is included in the translated error."""
    adapter = EnsembleRetrieverAdapter(
        retrievers=[StubRetriever()]
    )

    def failing_retrieve(*args, **kwargs):
        raise RuntimeError("failure")

    monkeypatch.setattr(
        adapter._optimizer,
        "retrieve_and_fuse",
        failing_retrieve,
    )

    with pytest.raises(EnsembleRetrievalError) as exc_info:
        adapter.retrieve("important query", top_k=5)

    assert "important query" in str(exc_info.value)


def test_ensemble_error_contains_context(monkeypatch):
    """Verify translated errors contain the expected adapter context."""
    adapter = EnsembleRetrieverAdapter(
        retrievers=[StubRetriever(), StubRetriever()]
    )

    def failing_retrieve(*args, **kwargs):
        raise RuntimeError("failure")

    monkeypatch.setattr(
        adapter._optimizer,
        "retrieve_and_fuse",
        failing_retrieve,
    )

    with pytest.raises(EnsembleRetrievalError) as exc_info:
        adapter.retrieve("python", top_k=7)

    context = exc_info.value.context

    assert context["stage"] == "retrieval"
    assert context["operation"] == "ensemble_retrieval"
    assert context["source"] == "EnsembleRetrieverAdapter"
    assert context["data"]["retriever_count"] == 2
    assert context["data"]["top_k"] == 7
