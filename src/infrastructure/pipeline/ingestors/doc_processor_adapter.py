import logging
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm
from typing import Dict, Any, List
from src.errors.domain_errors import (
                    ChunkingError,
                    DocumentProcessingError,
                    PayloadError)
from src.errors.context_decorator import error_contextualizer
from src.infrastructure.\
    pipeline.ingestors.chunking_strategies\
        .agnosticchunker_dispatcher import ChunkerService
from src.domain.ports.ingestors.doc_processor_interface import (
                                                            IDocumentProcessor
                                                        )
from src.domain.ports.ingestors.doc_loader_interface import RawDocument
from src.domain.contracts.dtos.index_payload_dto import IndexPayload
from src.domain.contracts.dtos.valid_chunk_dto import ValidChunk

logger = logging.getLogger(__name__)


class LocalDocumentProcessor(IDocumentProcessor):
    """Concrete orchestrator that uses an injected chunker strategy to split
    and systematically enrich raw file text with tracking metadata.
    """

    def __init__(self,
                 chunkers: ChunkerService) -> None:
        # Pass the injected chunker up to the BaseDocumentProcessor constructor
        # super().__init__(chunker=chunker_dispatcher)
        self._chunker_dispatcher = chunkers

    @error_contextualizer(stage="ingestion", operation="corpus_to_validchunk")
    def process_corpus(self,
                       corpus: List[RawDocument]) -> List[IndexPayload]:
        """Iterates over the document corpus, processing
        and chunking each file with progress tracking.
        """
        all_chunks: List[IndexPayload] = []
        # Document Processing Loop
        with logging_redirect_tqdm():
            for file_item in tqdm(
                corpus,
                total=len(corpus),
                unit=' chunks',
                desc="Extending corpus to create Index Payload",
                ncols=105,
                disable=False,
                leave=True,
                bar_format=("{desc}: {percentage:3.0f}%|{bar}| "
                            "{n_fmt}/{total_fmt} [{elapsed}<{remaining}, "
                            "{rate_fmt}]"),
            ):
                source_meta = {
                    "filename": file_item.filename,
                    "filepath": file_item.filepath,
                    "extension": file_item.extension,
                }
                try:
                    file_chunks = self._doc_chunking_and_payload(
                        raw_text=file_item.text_content,
                        file_path=file_item.filepath,
                        source_metadata=source_meta,
                    )
                    all_chunks.extend(file_chunks)
                except Exception as err:
                    raise DocumentProcessingError(
                        f"Failed processing file {file_item.filename}:"
                        f" {repr(err)} : {err.__cause__}",
                    ) from err
        return all_chunks

    @error_contextualizer(stage="ingestion", operation="chunk_to_indexpayload")
    def _doc_chunking_and_payload(self,
                                  raw_text: str,
                                  file_path: str,
                                  source_metadata: Dict[str, Any]
                                  ) -> List[IndexPayload]:
        """Splits the raw text and enriches each fragment with uniform
        tracking attributes.
        This is collecting a single text file, chunking it, and preparing
        the corresponding metadata.

        Args:
            raw_text: The complete textual contents of a single source file.
            source_metadata: A dictionary containing at least 'filename'
            and 'extension'.
        """
        processed_fragments: List[IndexPayload] = []
        try:
            raw_string_chunks: List[ValidChunk] =\
                self._chunker_dispatcher.chunk_file(
                text=raw_text,
                file_path=file_path,
                extension=source_metadata["extension"]
            )
            # Inside the chunk loop of LocalDocumentProcessor:
            for index, validchunk in enumerate(raw_string_chunks):
                try:
                    deterministic_id = f"{file_path}_chunk_{index}"
                    file_path = source_metadata["filepath"]
                    metadata_payload = {
                            "source_file": source_metadata["filename"],
                            "file_extension": source_metadata["extension"],
                            "chunk_index": index,
                        }
                    processed_fragments.append(
                        IndexPayload(
                            **validchunk.model_dump(),
                            chunk_id=deterministic_id,
                            metadata=metadata_payload
                        )
                    )
                except Exception as err:
                    raise PayloadError("Failed to instantiate payload:"
                                       f"{repr(err)} : {err.__cause__}")\
                                        from err
            return processed_fragments
        except (ChunkingError, PayloadError):
            raise
        except Exception as err:
            # Traps IndexPayload validation errors or unhandled
            # creation exceptions
            raise DocumentProcessingError(
                f"Failed to chunk document: {repr(err)} : {err.__cause__}")\
                    from err
