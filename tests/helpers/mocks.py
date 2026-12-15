from typing import List, Dict, Any
from src.domain.ports.indexer_interface import IIndexerAdapter


# ---------------------------------------------------------------------------
# Simple Diagnostic Poly Adapters
# ---------------------------------------------------------------------------
class DummyBM25Adapter(IIndexerAdapter):
    def index(self, chunks: List[Any]) -> None:
        print(f"[BM25] Successfully processed {len(chunks)} enriched chunks.")

    def save(self) -> None:
        print("[BM25] Saved persistent registry mapping state.")

    def load(self) -> None:
        pass

    def search(self, query: str, top_n: int = 5) -> List[Dict[str, Any]]:
        return []


class DummyChromaAdapter(IIndexerAdapter):
    def index(self, chunks: List[Any]) -> None:
        print(f"[Chroma] Vectorizing and registering {len(chunks)} documents.")

    def save(self) -> None:
        print("[Chroma] Composed persistent vector collection layer.")

    def load(self) -> None:
        pass

    def search(self, query: str, top_n: int = 5) -> List[Dict[str, Any]]:
        return []