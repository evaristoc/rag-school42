import json
import os

import pytest
from unittest.mock import patch

from src.domain.contracts.validation.valid_indexer import ValidBM25
from domain.contracts.dtos.index_payload_dto import EnrichedChunk
from src.infrastructure.pipeline.indexer_lexical import BM25_Adapter

from errors.domain_errors import (
    LexicalStoreIndexingError,
    LexicalStoreLoadError,
    LexicalStoreQueryError,
    LexicalStoreSaveError,
)


@pytest.fixture
def sample_corpus():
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


def test_bm25_index_builds_registry(tmp_path, sample_corpus):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))

    adapter.index(sample_corpus)

    assert adapter._engine is not None
    assert len(adapter._registry) == len(sample_corpus)
    assert adapter._registry[0]["chunk_id"] == "doc1"
    assert adapter._registry[1]["chunk_id"] == "doc2"
    assert adapter._registry[2]["chunk_id"] == "doc3"


def test_bm25_index_empty_corpus_does_nothing(tmp_path):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))

    adapter.index([])

    assert adapter._engine is None
    assert adapter._registry == []


def test_bm25_index_failure_raises_lexical_store_indexing_error(
    tmp_path,
    sample_corpus,
):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))

    with patch.object(
        adapter,
        "_tokenize",
        side_effect=RuntimeError("tokenizer failure"),
    ):
        with pytest.raises(LexicalStoreIndexingError) as exc_info:
            adapter.index(sample_corpus)

    assert "Failed to index" in str(exc_info.value)


def test_bm25_save_persists_registry(tmp_path, sample_corpus):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))
    adapter.index(sample_corpus)

    adapter.save()

    registry_file = os.path.join(str(tmp_path), "text_registry.json")

    assert os.path.isfile(registry_file)

    with open(registry_file, "r", encoding="utf-8") as f:
        saved_registry = json.load(f)

    assert isinstance(saved_registry, list)
    assert len(saved_registry) == len(sample_corpus)
    assert saved_registry[0]["chunk_id"] == "doc1"
    assert saved_registry[1]["text_content"] == (
        "Deep learning models require GPU memory optimization."
    )
    assert saved_registry[1]["metadata"] == {"source": "ml.md"}


def test_bm25_save_without_indexing_raises_runtime_error(tmp_path):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))

    with pytest.raises(RuntimeError) as exc_info:
        adapter.save()

    assert "Cannot save BM25 index before indexing" in str(exc_info.value)


def test_bm25_save_failure_raises_lexical_store_save_error(
    tmp_path,
    sample_corpus,
):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))
    adapter.index(sample_corpus)

    with patch.object(
        adapter._engine,
        "save",
        side_effect=OSError("disk failure"),
    ):
        with pytest.raises(LexicalStoreSaveError) as exc_info:
            adapter.save()

    assert "Failed to save BM25 index" in str(exc_info.value)


def test_bm25_load_restores_engine_and_registry(tmp_path, sample_corpus):
    valid_bm25 = ValidBM25(outdir=str(tmp_path))

    adapter = BM25_Adapter(valid_bm25)
    adapter.index(sample_corpus)
    adapter.save()

    fresh_adapter = BM25_Adapter(valid_bm25)

    assert fresh_adapter._engine is None
    assert fresh_adapter._registry == []

    fresh_adapter.load()

    assert fresh_adapter._engine is not None
    assert fresh_adapter._registry == [
        {
            "chunk_id": chunk.chunk_id,
            "text_content": chunk.text_content,
            "metadata": chunk.metadata,
        }
        for chunk in sample_corpus
    ]


def test_bm25_load_missing_directory_raises_lexical_store_load_error(
    tmp_path,
):
    missing_dir = str(tmp_path / "non_existent")
    adapter = BM25_Adapter(ValidBM25(outdir=missing_dir))

    with pytest.raises(LexicalStoreLoadError) as exc_info:
        adapter.load()

    assert "BM25 index files or registry missing" in str(exc_info.value)


def test_bm25_load_corrupted_registry_raises_lexical_store_load_error(
    tmp_path,
    sample_corpus,
):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))
    adapter.index(sample_corpus)
    adapter.save()

    registry_file = tmp_path / "text_registry.json"
    registry_file.write_text("INVALID JSON", encoding="utf-8")

    fresh_adapter = BM25_Adapter(
        ValidBM25(outdir=str(tmp_path))
    )

    with pytest.raises(LexicalStoreLoadError) as exc_info:
        fresh_adapter.load()

    assert "Corrupted or invalid BM25 index payload" in str(exc_info.value)


def test_bm25_search_returns_matching_registry_entry(
    tmp_path,
    sample_corpus,
):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))
    adapter.index(sample_corpus)

    result = adapter.search("GPU memory", top_n=1)

    assert isinstance(result, list)
    assert len(result) == 1
    assert result[0]["chunk_id"] == "doc2"


def test_bm25_search_without_indexing_returns_empty_list(tmp_path):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))

    result = adapter.search("python", top_n=5)

    assert result == []


def test_bm25_search_failure_raises_lexical_store_query_error(
    tmp_path,
    sample_corpus,
):
    adapter = BM25_Adapter(ValidBM25(outdir=str(tmp_path)))
    adapter.index(sample_corpus)

    with patch.object(
        adapter,
        "_tokenize",
        side_effect=RuntimeError("query tokenizer failure"),
    ):
        with pytest.raises(LexicalStoreQueryError) as exc_info:
            adapter.search("python", top_n=5)

    assert "BM25 retrieval search failed" in str(exc_info.value)


def test_bm25_full_lifecycle_save_load_search(tmp_path, sample_corpus):
    valid_bm25 = ValidBM25(outdir=str(tmp_path))

    adapter = BM25_Adapter(valid_bm25)
    adapter.index(sample_corpus)
    adapter.save()

    fresh_adapter = BM25_Adapter(valid_bm25)
    fresh_adapter.load()

    result = fresh_adapter.search("GPU memory", top_n=1)

    assert len(result) == 1
    assert result[0]["chunk_id"] == "doc2"
