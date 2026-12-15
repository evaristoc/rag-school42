import os
import shutil
import tempfile
import pytest

@pytest.fixture
def sandbox_dir():
    """Manages temporary disk isolation and automatic tear-down post-test."""
    temp_dir = tempfile.mkdtemp(prefix="ingestion_sandbox_")
    os.makedirs(os.path.join(temp_dir, "bm25"), exist_ok=True)
    os.makedirs(os.path.join(temp_dir, "chroma"), exist_ok=True)
    
    yield temp_dir
    
    # Cleanup post execution
    if os.path.exists(temp_dir):
        shutil.rmtree(temp_dir)

@pytest.fixture
def mocked_ingestion_environment(mocker, sandbox_dir):
    """Mocks external services/connectors for deterministic sandbox runs."""
    # Move all mocker patches previously inside execute() here
    mocker.patch("src.infrastructure.ingestors.file_loader.load_documents", return_value=[...])
    
    return {
        "output_dir": sandbox_dir,
    }