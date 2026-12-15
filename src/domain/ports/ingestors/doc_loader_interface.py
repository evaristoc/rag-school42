from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from src.domain.contracts.dtos.raw_document_dto import RawDocument


class IDocumentLoader(ABC):
    """Abstract Interface for document ingestion and local indexing loaders."""
    def __init__(self) -> None:
        self.skipped_files: List[Dict[str, str]] = []  # Failure manifest

    @abstractmethod
    def load_directory(self,
                       source_dir: str,
                       max_depth: Optional[int] = None) -> List[RawDocument]:
        """Discovers and builds memory representation of source files."""
        ...
