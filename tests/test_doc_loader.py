import pytest
from unittest.mock import patch

from src.infrastructure.pipeline.ingestors.doc_loader_adapter import DocumentLoader
from errors.domain_errors import (
    DocumentReadError,
    EmptyCorpusError,
    DocumentSourceNotFoundError,
)


@pytest.fixture
def mock_extensions():
    """Keep extension configuration deterministic."""
    with patch.object(
        DocumentLoader,
        "_set_allowed_ext",
        return_value={".py", ".md", ".txt"},
    ):
        yield


def test_load_directory_nonexistent_folder_raises_source_not_found(tmp_path):
    loader = DocumentLoader()
    non_existent_dir = str(tmp_path / "missing_folder")

    with pytest.raises(DocumentSourceNotFoundError) as exc_info:
        loader.load_directory(non_existent_dir, max_depth=None)

    assert "does not exist or is not a directory" in str(exc_info.value)


def test_load_directory_empty_folder_raises_empty_corpus(tmp_path, mock_extensions):
    loader = DocumentLoader()
    empty_dir = tmp_path / "empty_folder"
    empty_dir.mkdir()

    with pytest.raises(EmptyCorpusError) as exc_info:
        loader.load_directory(str(empty_dir), max_depth=None)

    assert "No valid text documents" in str(exc_info.value)


def test_loader_extracts_valid_and_skips_invalid(tmp_path, mock_extensions):
    (tmp_path / "main.py").write_text("print('hello')")
    (tmp_path / "notes.txt").write_text("Some notes.")
    (tmp_path / "virus.exe").write_text("MZ...")
    (tmp_path / "image.png").write_text("PNG...")

    loader = DocumentLoader()
    loader.load_directory(str(tmp_path), max_depth=None)

    assert len(loader.corpus) == 2

    filenames = {doc.filename for doc in loader.corpus}

    assert "main.py" in filenames
    assert "notes.txt" in filenames
    assert "virus.exe" not in filenames
    assert "image.png" not in filenames


def test_loader_max_depth_limitation(tmp_path, mock_extensions):
    (tmp_path / "level_0.py").write_text("level 0")

    level_1 = tmp_path / "subdir"
    level_1.mkdir()
    (level_1 / "level_1.py").write_text("level 1")

    level_2 = level_1 / "deep_subdir"
    level_2.mkdir()
    (level_2 / "level_2.py").write_text("level 2")

    loader = DocumentLoader()
    loader.load_directory(str(tmp_path), max_depth=0)

    filenames = {doc.filename for doc in loader.corpus}

    assert "level_0.py" in filenames
    assert "level_1.py" not in filenames
    assert "level_2.py" not in filenames


def test_loader_file_read_error_raises_document_read_error(
    tmp_path,
    mock_extensions,
):
    (tmp_path / "good.txt").write_text("I can be read.")
    (tmp_path / "bad.txt").write_text("I will cause an error.")

    loader = DocumentLoader()

    original_open = open

    def mocked_open(file, *args, **kwargs):
        if "bad.txt" in str(file):
            raise PermissionError("Access Denied")
        return original_open(file, *args, **kwargs)

    with patch("builtins.open", side_effect=mocked_open):
        with pytest.raises(DocumentReadError) as exc_info:
            loader.load_directory(str(tmp_path), max_depth=None)

    assert "Failed to read document" in str(exc_info.value)
    assert "bad.txt" in str(exc_info.value)


def test_loader_empty_corpus_raises_empty_corpus_error(
    tmp_path,
    mock_extensions,
):
    (tmp_path / "audio.mp3").write_text("music")
    (tmp_path / "video.mp4").write_text("movie")

    loader = DocumentLoader()

    with pytest.raises(EmptyCorpusError) as exc_info:
        loader.load_directory(str(tmp_path), max_depth=None)

    assert "No valid text documents" in str(exc_info.value)
