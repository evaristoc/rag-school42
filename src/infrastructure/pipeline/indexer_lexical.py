import os
import re
import json
import logging
import bm25s  # # type: ignore[import-untyped]
from pathlib import Path
from tqdm import tqdm
from typing import List, Dict, Any, Optional, Callable
from src.errors.base_errors import ErrorContext
from src.errors.domain_errors import (
    LexicalStoreError,
    LexicalStoreIndexingError,
    LexicalStoreLoadError,
    LexicalStoreQueryError,
    LexicalStoreSaveError,
)
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.dtos.query_result_dto import QueryResult
from src.domain.contracts.validation.valid_inputfolder import (
                                                ValidDBDirConfig,
                                                ValidLexIndexConfig)
from src.domain.ports.ingestors.lexicaltokenizer_interface import (
                                ILexicalTokenizer
)
from src.domain.contracts.mapping import FExtension, FType
from src.domain.contracts.dtos.index_payload_dto import IndexPayload
from src.domain.ports.indexer_interface import IIndexerAdapter, Savable
from src.domain.ports.retrievers.retrievers import IRetriever

# required to prevent bm25 reporting its own errors
logging.getLogger("bm25s").setLevel(logging.ERROR)
logger = logging.getLogger(__name__)


class BM25STokenizer:

    def __init__(self, tokenizer: Callable):
        self._tokenizer = tokenizer

    def tokenize(self, texts: List[str]) -> Any:
        return self._tokenizer.tokenize(texts)


class BM25_Adapter(IIndexerAdapter, IRetriever, Savable):
    def __init__(self,
                 dbdirs: ValidDBDirConfig,
                 config: ValidLexIndexConfig,
                 content_type: str,
                 tokenizer: ILexicalTokenizer) -> None:
        self._engine: bm25s.BM25 | None = None
        self._b = config.lex_b
        self._k1 = config.lex_k1
        self._sw: Optional[str] = config.lex_stopword
        self._ct = content_type
        self._tokenizer = tokenizer
        # Internal registry to map BM25 integer indices back to rich documents
        self._registry: List[Dict[str, Any]] = []
        self.storage_path = Path(str(dbdirs.storage_dir)) / "bm25" / self._ct
        self.storage_path.mkdir(parents=True, exist_ok=True)

    @property
    def engine_tag(self) -> str:
        return self.__class__.__name__.replace("_Adapter", "").lower()

    def _python_tokens(self, text: str) -> list[str]:
        tokens = []

        for token in re.findall(
            r"[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?",
            text.lower(),
        ):
            tokens.append(token)

            if "_" in token:
                tokens.extend(part for part in token.split("_") if part)

        return tokens

    def _tokenize(self, texts: List[str]) -> List[List[str]]:
        return self._tokenizer.lextokenize(texts)
        # return bm25s.tokenize(texts,
        #                       stopwords=self._sw,
        #                       stemmer=None,
        #                       show_progress=False)

    @error_contextualizer(stage="ingestion", operation="lexical_indexation")
    def index(self, payloads: List[IndexPayload]) -> None:
        if not payloads:
            return
        if self._engine is None:
            self._configure()
        try:
            allowed_extensions = FExtension[FType(self._ct)]
            accepted_payloads = [payload
                                 for payload in payloads
                                 if payload.metadata['file_extension']
                                 in allowed_extensions]
            raw_texts = [payload.text for payload
                         in accepted_payloads]
            for payload in accepted_payloads:
                fci: int = payload.first_character_index
                lci: int = payload.last_character_index
                record = {"file_path": payload.file_path,
                          "first_character_index": fci,
                          "last_character_index": lci,
                          "text": payload.text,
                          "chunk_id": payload.chunk_id}
                self._registry.append(record)
            # Fit the BM25 statistical matrix
            tokenized_corpus = self._tokenize(raw_texts)
            if self._engine:
                self._engine.index(tokenized_corpus)
        except LexicalStoreError:
            raise
        except Exception as err:
            raise LexicalStoreIndexingError(
                f"Failed to index {len(payloads)} payloads in BM25:"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=self.engine_tag,
                    data={
                        "payload_count": len(payloads),
                        "error_type": type(err).__name__, },
                )
            ) from err

    def _configure(self) -> None:
        self._engine = bm25s.BM25(b=self._b,
                                  k1=self._k1)

    @error_contextualizer(stage="persistence", operation="db_saving")
    def save(self) -> None:
        """Serializes both the sparse BM25 matrix AND
        the structural registry."""
        if self._engine is None:
            raise RuntimeError("Cannot save BM25 index before indexing.")
        try:
            # Save the native bm25s binary files
            self._engine.save(self.storage_path, allow_pickle=False)
            # Encapsulate the text registry mapping alongside it
            registry_path = os.path.join(self.storage_path,
                                         "text_registry.json")
            with open(registry_path, "w", encoding="utf-8") as f:
                json.dump(self._registry,
                          f,
                          ensure_ascii=False,
                          indent=2)
        except Exception as err:
            raise LexicalStoreSaveError(
                "Failed to save BM25 index or text registry to"
                f"'{self.storage_path}':"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                        source=str(self.storage_path),
                        data={
                            "engine": self.engine_tag,
                            "error_type": type(err).__name__,
                        },
                    )
            ) from err

    @error_contextualizer(stage="retrieval", operation="db_loading")
    def load(self) -> None:
        """Deserializes the index matrix and text registry into memory."""
        registry_path = os.path.join(self.storage_path, "text_registry.json")

        try:
            self._engine = bm25s.BM25.load(self.storage_path, mmap=False)
            with open(registry_path, "r", encoding="utf-8") as f:
                self._registry = json.load(f)
        except (FileNotFoundError, OSError) as err:
            raise LexicalStoreLoadError(
                f"BM25 index files/registry missing at '{self.storage_path}':"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=str(self.storage_path),
                    data={
                        "engine": self.engine_tag,
                        "error_type": type(err).__name__,
                    },
                )
            ) from err
        except Exception as err:
            raise LexicalStoreLoadError(
                f"Corrupted/Invalid BM25 payload at '{self.storage_path}':"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=str(self.storage_path),
                    data={
                        "engine": self.engine_tag,
                        "error_type": type(err).__name__,
                    },
                )
            ) from err

    @error_contextualizer(stage="retrieval", operation="db_retrieving")
    def index_retrieve(self,
                       question: list[str],
                       k: int) -> List[List[QueryResult]]:
        if self._engine is None or not self._registry:
            return []
        try:
            # tokenized_query = bm25s.tokenize(
            #     texts=question,
            #     stopwords='en',
            #     stemmer=None,
            #     show_progress=False
            # )
            tokenized_query = self._tokenize(question)
            # batch of questions => batches or indices and scores
            indices, scores = self._engine.retrieve(tokenized_query,
                                                    k=k)
            logger.debug(
                f"bm25_indexes={indices} scores={scores}",
            )
            # print(f"bm25_indexes={indices} scores={scores}")
            results: List[List[QueryResult]] = []
            # assumes it will be a numpy, which is what it is given
            # values are sorted from more likely to less
            # this is List[List[indices | scores]]
            for hits, scrs in tqdm(zip(indices, scores),
                                   total=len(indices),
                                   ncols=10,
                                   desc="Retrieving search results",
                                   leave=False):
                # print("ok", hits)
                # converting hits into List[QueryResults]
                query_results: list[QueryResult] = []
                for hit, score in zip(hits, scrs):
                    idx = int(hit)
                    if not 0 <= idx < len(self._registry):
                        continue
                    indexedchunk = self._registry[idx]
                    # Extract fields safely from your registry item
                    query_results.append(
                        QueryResult(
                            chunk_id=str(indexedchunk.get("chunk_id", "")),
                            text=str(indexedchunk.get("text", "")),
                            score=float(score),
                            file_path=str(indexedchunk.get("file_path", "")),
                            first_character_index=int(indexedchunk
                                                      .get(
                                                        "first"
                                                        "_character_index",
                                                        -1
                                                        )),
                            last_character_index=int(indexedchunk
                                                     .get(
                                                        "last_character_index",
                                                        -1
                                                        ))
                        )
                    )
                # Appending List[QueryResults] into List[List[QueryResults]]
                results.append(query_results)
            return results
        except LexicalStoreError:
            raise
        except Exception as err:
            raise LexicalStoreQueryError(
                f"BM25 retrieval search failed for query:"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=getattr(self, "engine_tag", "bm25"),
                    data={
                        "k": k,
                        "error_type": type(err).__name__,
                    },
                )
            ) from err
