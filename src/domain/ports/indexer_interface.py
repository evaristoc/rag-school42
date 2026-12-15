from abc import ABC, abstractmethod
from typing import List
from src.domain.contracts.dtos.index_payload_dto import IndexPayload


# capabilities
class Savable:
    def save(self) -> None:
        ...


class Closable:
    def close(self) -> None:
        ...


class IIndexerAdapter(ABC):
    """
    index()	Add/index data into the adapter's in-memory or working index
    save()	Persist the current index/state to durable storage
    load()	Reconstruct/open an existing persisted index
    search()	Query the currently loaded/available index
    """
    @property
    @abstractmethod
    def engine_tag(self) -> str:
        ...

    @abstractmethod
    def index(self, corpus: List[IndexPayload]) -> None:
        ...

    @abstractmethod
    def load(self) -> None:
        """
        In general, it means:
        'Make an existing persisted index available for searching through this
        adapter.'
        It will be used differently by adapted indexer according to
        indexer life cycle.
        """
        ...
