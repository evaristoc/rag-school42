import inspect
import logging

import pytest
from chromadb.api.types import EmbeddingFunction
from domain.contracts.validation.valid_indexer import ValidChromaDB
from domain.contracts.dtos.index_payload_dto import EnrichedChunk
from src.infrastructure.pipeline.indexer_vector import Chroma_Adapter


logger = logging.getLogger(__name__)

# TODO check this trace below... it is actually producing lots of logs
logger.debug(
    "[database] Chroma EmbeddingFunction protocol:\n%s",
    inspect.getsource(EmbeddingFunction),
)


@pytest.fixture
def sample_corpus():
    """Provide a small representative corpus."""
    return [
        EnrichedChunk(
            chunk_id="doc1",
            text_content="Python asynchronous programming with asyncio",
            metadata={"source": "async.md"},
        ),
        EnrichedChunk(
            chunk_id="doc2",
            text_content="Deep learning models require GPU memory optimization.",
            metadata={"source": "ml.md"},
        ),
        EnrichedChunk(
            chunk_id="doc3",
            text_content="Database indexing speeds up SQL SELECT queries.",
            metadata={"source": "sql.md"},
        ),
    ]


@pytest.fixture
def chroma_config(tmp_path):
    """Provide a Chroma configuration using a temporary persistent directory."""
    return ValidChromaDB(
        outdir=str(tmp_path),
        url="http://localhost:11434",
        model_name="test-model",
        llmprovider="ollama",
    )


@pytest.fixture
def adapter(chroma_config):
    """Provide a fresh Chroma adapter."""
    return Chroma_Adapter(chroma_config)


def test_chroma_engine_tag(adapter):
    """Verify the adapter exposes the expected engine tag."""
    assert adapter.engine_tag == "chroma"


def test_chroma_construction_starts_unconfigured(adapter):
    """Verify construction does not initialize Chroma resources."""
    assert adapter._engine is None
    assert adapter._embedding is None


def test_chroma_index_empty_corpus_does_nothing(adapter):
    """Verify indexing an empty corpus leaves the adapter unchanged."""
    adapter.index([])

    assert adapter._engine is None
    assert adapter._embedding is None


def test_chroma_index_configures_adapter(
    adapter,
    sample_corpus,
    monkeypatch,
):
    """Verify indexing lazily configures the Chroma client and embedding."""
    fake_client = object()
    fake_embedding = object()

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.chromadb.PersistentClient",
        lambda path: fake_client,
    )

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.embedding_functions."
        "OllamaEmbeddingFunction",
        lambda url, model_name: fake_embedding,
    )

    collection = type(
        "FakeCollection",
        (),
        {"add": lambda self, **kwargs: None},
    )()

    monkeypatch.setattr(
        adapter,
        "_get_collection",
        lambda: collection,
    )

    adapter.index(sample_corpus)

    assert adapter._engine is fake_client
    assert adapter._embedding is fake_embedding


def test_chroma_index_adds_chunks_to_collection(
    adapter,
    sample_corpus,
    monkeypatch,
):
    """Verify IDs, documents, and metadata are passed unchanged to Chroma."""
    captured = {}

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.chromadb.PersistentClient",
        lambda path: object(),
    )

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.embedding_functions."
        "OllamaEmbeddingFunction",
        lambda url, model_name: object(),
    )

    class FakeCollection:
        def add(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(
        adapter,
        "_get_collection",
        lambda: FakeCollection(),
    )

    adapter.index(sample_corpus)

    assert captured["ids"] == ["doc1", "doc2", "doc3"]

    assert captured["documents"] == [
        chunk.text_content
        for chunk in sample_corpus
    ]

    assert captured["metadatas"] == [
        chunk.metadata
        for chunk in sample_corpus
    ]


def test_chroma_index_multiple_chunks(
    adapter,
    sample_corpus,
    monkeypatch,
):
    """Verify all chunks are indexed in a single collection call."""
    captured = {}

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.chromadb.PersistentClient",
        lambda path: object(),
    )

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.embedding_functions."
        "OllamaEmbeddingFunction",
        lambda url, model_name: object(),
    )

    class FakeCollection:
        def add(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr(
        adapter,
        "_get_collection",
        lambda: FakeCollection(),
    )

    adapter.index(sample_corpus)

    assert len(captured["ids"]) == 3
    assert len(captured["documents"]) == 3
    assert len(captured["metadatas"]) == 3


def test_chroma_search_returns_normalized_results(
    adapter,
    monkeypatch,
):
    """Verify Chroma's nested result structure is normalized."""
    adapter._engine = object()

    raw_results = {
        "ids": [["doc2"]],
        "documents": [
            ["Deep learning models require GPU memory optimization."]
        ],
        "metadatas": [[{"source": "ml.md"}]],
    }

    class FakeCollection:
        def query(self, **kwargs):
            return raw_results

    monkeypatch.setattr(
        adapter,
        "_get_collection",
        lambda: FakeCollection(),
    )

    result = adapter.search("GPU memory", top_n=1)

    assert result == [
        {
            "chunk_id": "doc2",
            "text_content": (
                "Deep learning models require GPU memory optimization."
            ),
            "metadata": {"source": "ml.md"},
        }
    ]


def test_chroma_search_respects_top_n(
    adapter,
    monkeypatch,
):
    """Verify the requested top_n is passed to Chroma."""
    adapter._engine = object()

    captured = {}

    class FakeCollection:
        def query(self, **kwargs):
            captured.update(kwargs)
            return {
                "ids": [["doc1", "doc2"]],
                "documents": [["one", "two"]],
                "metadatas": [
                    [{"source": "a"}, {"source": "b"}]
                ],
            }

    monkeypatch.setattr(
        adapter,
        "_get_collection",
        lambda: FakeCollection(),
    )

    adapter.search("query", top_n=2)

    assert captured["query_texts"] == ["query"]
    assert captured["n_results"] == 2


def test_chroma_search_without_indexing_returns_empty_list(adapter):
    """Verify search safely returns no results before initialization."""
    assert adapter.search("python", top_n=5) == []


def test_chroma_format_results():
    """Verify valid Chroma results are converted to registry dictionaries."""
    adapter = Chroma_Adapter.__new__(Chroma_Adapter)

    raw_results = {
        "ids": [["doc1", "doc2"]],
        "documents": [["text one", "text two"]],
        "metadatas": [
            [{"source": "a"}, {"source": "b"}]
        ],
    }

    result = adapter._format_results(raw_results)

    assert result == [
        {
            "chunk_id": "doc1",
            "text_content": "text one",
            "metadata": {"source": "a"},
        },
        {
            "chunk_id": "doc2",
            "text_content": "text two",
            "metadata": {"source": "b"},
        },
    ]


@pytest.mark.parametrize(
    "raw_results",
    [
        {},
        {"ids": []},
        {"ids": [[]]},
        None,
    ],
)
def test_chroma_format_results_empty_results(raw_results):
    """Verify empty Chroma responses produce an empty result list."""
    adapter = Chroma_Adapter.__new__(Chroma_Adapter)

    assert adapter._format_results(raw_results) == []


def test_chroma_load_configures_fresh_adapter(
    adapter,
    monkeypatch,
):
    """Verify load establishes Chroma resources on a fresh adapter."""
    fake_client = object()
    fake_embedding = object()

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.chromadb.PersistentClient",
        lambda path: fake_client,
    )

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.embedding_functions."
        "OllamaEmbeddingFunction",
        lambda url, model_name: fake_embedding,
    )

    adapter.load()

    assert adapter._engine is fake_client
    assert adapter._embedding is fake_embedding


def test_chroma_close_releases_resources(adapter):
    """Verify close releases the Chroma client and embedding references."""
    fake_engine = type(
        "FakeEngine",
        (),
        {
            "close": lambda self: None,
            "clear_system_cache": lambda self: None,
        },
    )()

    adapter._engine = fake_engine
    adapter._embedding = object()

    adapter.close()

    assert adapter._engine is None
    assert adapter._embedding is None


def test_chroma_close_without_engine_is_safe(adapter):
    """Verify close is safe when the adapter was never initialized."""
    adapter.close()

    assert adapter._engine is None
    assert adapter._embedding is None


def test_chroma_unsupported_llmprovider_raises(
    adapter,
):
    """Verify unsupported embedding providers fail during configuration."""
    adapter._llmprovider = "unsupported"

    with pytest.raises(VectorStoreConfigurationError):
        adapter.load()


def test_chroma_index_wraps_collection_errors(
    adapter,
    sample_corpus,
    monkeypatch,
):
    """Verify collection/indexing failures become LexicalStoreIndexingError."""
    adapter._engine = object()

    class FakeCollection:
        def add(self, **kwargs):
            raise RuntimeError("database failure")

    monkeypatch.setattr(
        adapter,
        "_get_collection",
        lambda: FakeCollection(),
    )

    with pytest.raises(VectorStoreIndexingError) as exc_info:
        adapter.index(sample_corpus)

    assert "database failure" in str(exc_info.value)


def test_chroma_search_wraps_collection_errors(
    adapter,
    monkeypatch,
):
    """Verify query failures become LexicalStoreQueryError."""
    adapter._engine = object()

    class FakeCollection:
        def query(self, **kwargs):
            raise RuntimeError("query failure")

    monkeypatch.setattr(
        adapter,
        "_get_collection",
        lambda: FakeCollection(),
    )

    with pytest.raises(VectorStoreQueryError) as exc_info:
        adapter.search("python")

    assert "query failure" in str(exc_info.value)


def test_chroma_load_missing_or_invalid_resources_wraps_error(
    adapter,
    monkeypatch,
):
    """Verify load failures become LexicalStoreLoadError."""
    def failing_client(path):
        raise FileNotFoundError("persistent database missing")

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.chromadb.PersistentClient",
        failing_client,
    )

    with pytest.raises(VectorStoreConfigurationError) as exc_info:
        adapter.load()

    assert "persistent database missing" in str(exc_info.value)


def test_chroma_persistence_across_adapter_instances(
    chroma_config,
    sample_corpus,
    monkeypatch,
):
    """
    Verify a persistent Chroma collection survives adapter replacement.

    Ollama is not contacted: a deterministic fake embedding function is used.
    """

    class FakeEmbedding:
        """Minimal Chroma-compatible embedding function for tests."""

        @staticmethod
        def name():
            return "test-embedding"

        def __call__(self, input):
            return [[0.1, 0.2, 0.3] for _ in input]

        def get_config(self):
            return {}

        def embed_query(self, input):
            return self.__call__(input)

        @staticmethod
        def build_from_config(config):
            return FakeEmbedding()

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.embedding_functions."
        "OllamaEmbeddingFunction",
        lambda url, model_name: FakeEmbedding(),
    )

    first_adapter = Chroma_Adapter(chroma_config)

    first_adapter.index(sample_corpus)
    first_adapter.close()

    second_adapter = Chroma_Adapter(chroma_config)

    assert second_adapter._engine is None

    second_adapter.load()

    assert second_adapter._engine is not None

    collection = second_adapter._get_collection()

    result = collection.get(
        ids=["doc1", "doc2", "doc3"],
    )

    assert set(result["ids"]) == {
        "doc1",
        "doc2",
        "doc3",
    }

    assert set(result["documents"]) == {
        chunk.text_content
        for chunk in sample_corpus
    }

    second_adapter.close()


def test_chroma_full_lifecycle_index_close_load_search(
    chroma_config,
    sample_corpus,
    monkeypatch,
):
    """
    Verify the complete Chroma lifecycle:

    index -> close -> fresh adapter -> load -> search
    """

    class FakeEmbedding:
        """Minimal Chroma-compatible embedding function for tests."""

        @staticmethod
        def name():
            return "test-embedding"

        def __call__(self, input):
            return [[0.1, 0.2, 0.3] for _ in input]

        def get_config(self):
            return {}

        def embed_query(self, input):
            return self.__call__(input)

        @staticmethod
        def build_from_config(config):
            return FakeEmbedding()

    monkeypatch.setattr(
        "src.infrastructure.pipeline.indexer_vector.embedding_functions."
        "OllamaEmbeddingFunction",
        lambda url, model_name: FakeEmbedding(),
    )

    adapter = Chroma_Adapter(chroma_config)

    adapter.index(sample_corpus)
    adapter.close()

    fresh_adapter = Chroma_Adapter(chroma_config)

    assert fresh_adapter._engine is None

    fresh_adapter.load()

    assert fresh_adapter._engine is not None

    result = fresh_adapter.search(
        "GPU memory",
        top_n=1,
    )

    assert isinstance(result, list)
    assert len(result) == 1

    assert result[0]["chunk_id"] in {
        "doc1",
        "doc2",
        "doc3",
    }

    fresh_adapter.close()
