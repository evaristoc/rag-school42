import logging
from typing import List
from langchain_text_splitters import (RecursiveCharacterTextSplitter,
                                      Language)
from src.errors.domain_errors import ChunkingError
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
                                                ValidChunkerConfig)
from src.domain.contracts.dtos.valid_chunk_dto import ValidChunk
from src.domain.ports.ingestors.chunker_interface import IChunker

logger = logging.getLogger(__name__)


class MarkdownChunking_Strategy(IChunker):

    def __init__(self, config: ValidChunkerConfig) -> None:
        super().__init__(config.chunk_size, config.chunk_overlap)
        # I am keeping this splitter instead of the Markdown one
        # because we want to enforce exact chunk size AND char
        # location in the document. Markdown dont keep that loc.
        # This splitter will introduce default separators, but I cant
        # control them as for Markdown
        # These are the one used (#, ##, \n\n)
        self._splitter = RecursiveCharacterTextSplitter.from_language(
            language=Language.MARKDOWN,
            chunk_size=self.chunk_size,
            chunk_overlap=int(self.chunk_size * self.chunk_overlap),
            add_start_index=True  # exact doc char
        )

    @error_contextualizer(stage="ingestion", operation="chunking")
    def split_text(
        self,
        text: str,
        file_path: str,
    ) -> List[ValidChunk]:

        if not text.strip():
            return []

        try:
            documents = self._splitter.create_documents([text])
            return [
                ValidChunk(
                    file_path=file_path,
                    text=doc.page_content,
                    first_character_index=doc.metadata["start_index"],
                    last_character_index=(doc.metadata["start_index"]
                                          + len(doc.page_content))
                )
                for doc in documents if doc.page_content.strip()
            ]
        except Exception as err:
            raise ChunkingError(
                f"Markdown splitting failed: {err}"
            ) from err


class SentenceChunking_Strategy(IChunker):
    """Standard recursive text splitter optimized for general
    prose/documentation."""
    def __init__(self, config: ValidChunkerConfig) -> None:
        super().__init__(config.chunk_size, config.chunk_overlap)
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=int(self.chunk_size * self.chunk_overlap),
            separators=["\n\n", "\n", ".", " ", ""],
            add_start_index=True
        )

    @error_contextualizer(stage="ingestion", operation="chunking")
    def split_text(self, text: str, file_path: str) -> List[ValidChunk]:
        if not text.strip():
            return []
        try:
            documents = self._splitter.create_documents([text])
            return [
                ValidChunk(
                    file_path=file_path,
                    text=doc.page_content,
                    first_character_index=doc.metadata["start_index"],
                    last_character_index=(doc.metadata["start_index"]
                                          + len(doc.page_content))
                )
                for doc in documents if doc.page_content.strip()
            ]
        except Exception as err:
            logger.error(f"Sentence chunking failed: {err}")
            raise ChunkingError(
                f"Sentence chunking failed: {str(err)}") from err


class CodeChunking_Strategy(IChunker):
    """Language-aware code splitter using syntax
    boundaries (classes, functions)."""
    def __init__(self,
                 config: ValidChunkerConfig,
                 language: str = "python") -> None:
        super().__init__(config.chunk_size, config.chunk_overlap)
        lang_enum = getattr(Language, language.upper(), Language.PYTHON)
        self._splitter = RecursiveCharacterTextSplitter.from_language(
            language=lang_enum,
            chunk_size=self.chunk_size,
            chunk_overlap=int(self.chunk_size * self.chunk_overlap),
            add_start_index=True
        )

    @error_contextualizer(stage="ingestion",
                          operation="chunking")
    def split_text(self, text: str, file_path: str) -> List[ValidChunk]:
        if not text.strip():
            return []
        try:
            documents = self._splitter.create_documents([text])
            return [
                ValidChunk(
                    file_path=file_path,
                    text=doc.page_content,
                    first_character_index=doc.metadata["start_index"],
                    last_character_index=(doc.metadata["start_index"]
                                          + len(doc.page_content))
                )
                for doc in documents if doc.page_content.strip()
            ]
        except Exception as err:
            logger.error(f"Code chunking failed: {err}")
            raise ChunkingError(f"Code chunking failed: {str(err)}") from err
