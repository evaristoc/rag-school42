from abc import ABC, abstractmethod
from typing import List
from src.domain.contracts.dtos.valid_chunk_dto import ValidChunk


class IChunker(ABC):
    def __init__(
        self,
        chunk_size: int = 1500,
        chunk_overlap: float = 0.1
    ) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    @abstractmethod
    def split_text(self, text: str, file_path: str) -> List[ValidChunk]:
        """
        Accepts a single document string and cuts it into a list of
        text segments.
        """
        ...
