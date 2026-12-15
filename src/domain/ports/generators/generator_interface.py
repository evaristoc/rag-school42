from abc import ABC, abstractmethod
from src.domain.contracts.dtos.minimal_source_dto import MinimalSource


class IGenerator(ABC):
    @abstractmethod
    def generate_answer(self,
                        question: str,
                        llm_context: list[MinimalSource]
                        ) -> str:
        """Synthesizes a domain response using retrieved context chunks."""
        pass
