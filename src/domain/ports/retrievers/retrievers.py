from abc import ABC, abstractmethod
from typing import List
from src.domain.contracts.dtos.query_result_dto import QueryResult


class IRetriever(ABC):
    """
    Abstract Port for search providers (BM25, Chroma, hybrid).
    """

    @abstractmethod
    def index_retrieve(self,
                       question: list[str],
                       k: int) -> List[List[QueryResult]]:
        """
        Fetch ranked search results for a given query.
        """
        pass


class ILanguageModelProvider(ABC):
    """
    Abstract Port for raw LLM execution backends (e.g., Ollama daemon).
    """

    @abstractmethod
    def is_healthy(self) -> bool:
        """
        Verify transport layer connectivity to the LLM engine.
        """
        pass

    @abstractmethod
    def generate_raw(self, prompt: str) -> str:
        """
        Send a raw prompt string and return the unformatted text response.
        """
        pass


class IGenerator(ABC):
    """Abstract Port for prompt-engineered generation engines (e.g., DSPy)."""

    @abstractmethod
    def generate(self, question: str, context: List[QueryResult]) -> str:
        """Synthesize an answer using the provided domain context chunks."""
        pass
