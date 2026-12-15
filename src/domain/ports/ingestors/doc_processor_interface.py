from abc import ABC, abstractmethod
from typing import Dict, Any, List
from src.domain.ports.ingestors.doc_loader_interface import RawDocument
from src.domain.contracts.dtos.index_payload_dto import IndexPayload


class IDocumentProcessor(ABC):
    """
    Abstract Strategy that orchestrates text splitting and metadata
    decoration.
    Acts as the unified interface for the data processing stage before handing
    payloads down to the storage indexers.
    """

    @abstractmethod
    def process_corpus(self,
                       corpus: List[RawDocument]) -> List[IndexPayload]:
        ...

    @abstractmethod
    def _doc_chunking_and_payload(self,
                                  raw_text: str,
                                  file_path: str,
                                  source_metadata: Dict[str, Any]
                                  ) -> List[IndexPayload]:
        """
        Splits the raw text and enriches each fragment with tracking
        attributes.
        """
        pass
