import logging
import ast
import re
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.errors.domain_errors import ChunkingError
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
                                                ValidChunkerConfig)
from src.domain.contracts.dtos.valid_chunk_dto import ValidChunk
from src.domain.ports.ingestors.chunker_interface import IChunker

logger = logging.getLogger(__name__)


def split_oversized(
    text: str,
    file_path: str,
    start: int,
    end: int,
    config: ValidChunkerConfig,
) -> List[ValidChunk]:
    """
    Split oversized structural units using a sliding window.

    FLOW:
        Calculate overlap and step
                 |
                 v
        position = start
                 |
                 v
        Extract [position : position + chunk_size]
                 |
                 v
        Create ValidChunk with absolute source offsets
                 |
                 v
        Reached end? ---- YES ---> Return chunks
                 |
                 NO
                 v
        position += chunk_size - overlap
                 |
                 +----> Repeat

    Goal:
        Maintain contextual continuity between consecutive
        chunks through overlapping windows.
    """
    # FLOW:
    # Calculate overlap and step
    #      |
    #      v
    # position = start
    #      |
    #      v
    # Extract [position : position + chunk_size]
    #      |
    #      v
    # Create ValidChunk with absolute source offsets
    #      |
    #      v
    # Reached end? ---- YES ---> Return chunks
    #      |
    #      NO
    #      v
    # position += chunk_size - overlap
    #      |
    #      +----> Repeat
    #
    # Goal: Split oversized units while preserving context
    #       through overlapping sliding windows.
    max_size = config.chunk_size
    overlap = int(max_size * config.chunk_overlap)
    step = max(1, max_size - overlap)
    chunks = []
    position = start
    while position < end:
        chunk_end = min(position + max_size, end)
        chunk_text = text[position:chunk_end]
        if chunk_text.strip():
            chunks.append(
                ValidChunk(
                    file_path=file_path,
                    text=chunk_text,
                    first_character_index=position,
                    last_character_index=chunk_end,
                )
            )
        if chunk_end >= end:
            break
        position += step
    return chunks


def make_chunks(
    text: str,
    file_path: str,
    start: int,
    end: int,
    config: ValidChunkerConfig,
) -> List[ValidChunk]:
    """
    Preserve structural boundaries whenever possible.

    FLOW:
        Structural Unit
             |
             v
        Empty or invalid? -------- YES ---> Return []
             |
             NO
             v
        Size <= chunk_size? ------ YES ---> One ValidChunk
             |
             NO
             v
        split_oversized() ----------------> Multiple ValidChunks

    Goal:
        Preserve semantic boundaries and only subdivide
        structural units when they exceed chunk_size.
    """
    # ============================================================
    # make_chunks()
    #
    # Input: A structural unit (Python function, class, Markdown
    #        section, etc.) with its original source boundaries.
    #
    #                         START
    #                           |
    #                           v
    #                 +-------------------+
    #                 | Is start >= end ? |
    #                 +-------------------+
    #                     | YES    | NO
    #                     v        v
    #                  Return   Is content
    #                   []      empty/blank?
    #                              |
    #                       +------+------+
    #                       |             |
    #                      YES            NO
    #                       |             |
    #                       v             v
    #                    Return    Is unit size <=
    #                      []       chunk_size?
    #                                  |
    #                            +-----+-----+
    #                            |           |
    #                           YES          NO
    #                            |           |
    #                            v           v
    #                      Create ONE   Call split_oversized()
    #                      ValidChunk          |
    #                            |             |
    #                            |             v
    #                            |       Multiple ValidChunks
    #                            |             |
    #                            +------+------+
    #                                   |
    #                                   v
    #                              RETURN
    #
    # ============================================================
    #
    # RULE:
    # Preserve structural boundaries whenever possible.
    # Only oversized units are subdivided.
    # ============================================================
    if start >= end or not text[start:end].strip():
        return []
    if end - start <= config.chunk_size:
        return [
            ValidChunk(
                file_path=file_path,
                text=text[start:end],
                first_character_index=start,
                last_character_index=end,
            )
        ]
    return split_oversized(
        text=text,
        file_path=file_path,
        start=start,
        end=end,
        config=config,
    )


class MarkdownChunking_Strategy(IChunker):
    """
    Structure-aware Markdown chunking based on ATX headings.

    Each Markdown section is treated as an independent
    structural unit.

    FLOW:

        Markdown Document
                |
                v
        Read document line by line
                |
                v
        Is line inside fenced code?
                |
          +-----+------+
          |            |
         YES           NO
          |            |
          v            v
       Ignore      Is line a heading?
       heading          |
                   +----+----+
                   |         |
                  YES        NO
                   |         |
                   v         v
             Record offset  Continue
                   |
                   v
          Build section boundaries
                   |
                   v
             Extract sections
                   |
                   v
              make_chunks()
                   |
                   v
          +--------+--------+
          |                 |
       Fits size        Too large
          |                 |
          v                 v
      One ValidChunk   split_oversized()
          |                 |
          +--------+--------+
                   |
                   v
          Return List[ValidChunk]

    IMPORTANT:
        - ATX headings (# to ######) define section boundaries.
        - Headings inside fenced code blocks are ignored.
        - Each heading stays with its corresponding section.
        - Oversized sections use sliding-window splitting.
        - Original source offsets are preserved.
    """

    HEADING_PATTERN = re.compile(r"^ {0,3}#{1,6}[ \t]+")
    FENCE_PATTERN = re.compile(r"^ {0,3}(`{3,}|~{3,})")

    def __init__(self, config: ValidChunkerConfig) -> None:
        super().__init__(
            config.chunk_size,
            config.chunk_overlap,
        )
        self.config = config

    @error_contextualizer(
        stage="ingestion",
        operation="chunking",
    )
    def split_text(
        self,
        text: str,
        file_path: str,
    ) -> List[ValidChunk]:
        """
        Split Markdown documents according to their headings.

        FLOW:
            Markdown Source
                  |
                  v
            Detect headings
                  |
                  v
            Calculate boundaries
                  |
                  v
            Extract sections
                  |
                  v
            make_chunks()
                  |
                  v
            Accumulate ValidChunks
                  |
                  v
                Return

        Raises:
            ChunkingError: If Markdown chunking fails.
        """
        if not text.strip():
            return []
        try:
            boundaries = [0]
            offset = 0
            fence_char = None
            fence_length = 0
            for line in text.splitlines(keepends=True):
                stripped = line.rstrip("\r\n")
                fence_match = self.FENCE_PATTERN.match(stripped)
                if fence_match:
                    marker = fence_match.group(1)
                    marker_char = marker[0]
                    marker_length = len(marker)
                    if fence_char is None:
                        fence_char = marker_char
                        fence_length = marker_length
                    elif (
                        marker_char == fence_char
                        and marker_length >= fence_length
                    ):
                        fence_char = None
                        fence_length = 0
                elif (
                    fence_char is None
                    and self.HEADING_PATTERN.match(stripped)
                ):
                    if offset not in boundaries:
                        boundaries.append(offset)
                offset += len(line)
            boundaries.append(len(text))
            chunks = []
            for start, end in zip(
                boundaries,
                boundaries[1:],
            ):
                chunks.extend(
                    make_chunks(
                        text=text,
                        file_path=file_path,
                        start=start,
                        end=end,
                        config=self.config,
                    )
                )
            return chunks
        except Exception as err:
            logger.error(
                f"Markdown chunking failed: {err}"
            )
            raise ChunkingError(
                f"Markdown chunking failed: {str(err)}"
            ) from err


class SentenceChunking_Strategy(IChunker):
    """
    Recursive text splitting optimized for general prose,
    documentation and unstructured text.

    Uses LangChain's RecursiveCharacterTextSplitter.

    FLOW:

        Input Text
             |
             v
        Is text empty?
             |
        +----+----+
        |         |
       YES        NO
        |         |
        v         v
      Return   RecursiveCharacterTextSplitter
       []             |
                      v
              Apply separators in order:
                 1. Paragraphs (\\n\\n)
                 2. Lines (\\n)
                 3. Sentences (.)
                 4. Words (space)
                 5. Characters ("")
                      |
                      v
              Respect chunk_size
                      |
                      v
              Apply chunk_overlap
                      |
                      v
              Generate Documents
                      |
                      v
              Extract start_index
                      |
                      v
              Convert to ValidChunk
                      |
                      v
              Return List[ValidChunk]

    IMPORTANT:
        - No AST or heading parsing is performed.
        - Splitting prefers larger semantic boundaries first.
        - Overlap maintains context between consecutive chunks.
        - Original character offsets are preserved.
    """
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
        """
        Generate chunks from general-purpose text.

        FLOW:
            Input Text
                 |
                 v
            Recursive Splitter
                 |
                 v
            Generate Documents
                 |
                 v
            Extract page_content
                 |
                 v
            Extract start_index
                 |
                 v
            Calculate end_index
                 |
                 v
            Create ValidChunk instances
                 |
                 v
               Return

        Raises:
            ChunkingError: If recursive splitting fails.
        """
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
    """
    Structure-aware Python chunking using the Abstract Syntax Tree.

    Each top-level function, asynchronous function and class
    is treated as an independent structural unit.

    FLOW:

        Python Source Code
                |
                v
           ast.parse()
                |
          +-----+------+
          |            |
       Success       Failure
          |            |
          v            v
      Inspect AST   Text Fallback
          |
          v
      Extract top-level definitions
          |
          v
      Calculate original source offsets
          |
          v
      Is there code before the definition?
          |
          +---- YES ---> make_chunks() [Preamble]
          |
          v
      make_chunks() [Function / Class]
          |
          v
      Repeat for remaining definitions
          |
          v
      Process remaining module-level code
          |
          v
      Return List[ValidChunk]

    IMPORTANT:
        - Functions and classes are kept independent.
        - Imports and module-level statements are preserved.
        - Oversized definitions are split using sliding windows.
        - All offsets refer to the original source file.
        - Invalid Python falls back to recursive chunking.
    """

    def __init__(self, config: ValidChunkerConfig, language: str = "python") -> None:
        super().__init__(
            config.chunk_size,
            config.chunk_overlap,
        )
        _ = language
        self.config = config

    @staticmethod
    def _line_offsets(text: str) -> List[int]:
        offsets = [0]
        for line in text.splitlines(keepends=True):
            offsets.append(offsets[-1] + len(line))
        return offsets

    @staticmethod
    def _to_character_offset(
        text: str,
        line_offsets: List[int],
        line_number: int,
        byte_column: int,
    ) -> int:
        """
        Convert AST UTF-8 byte columns into Python character offsets.
        """

        line_start = line_offsets[line_number - 1]
        line_end = (
            line_offsets[line_number]
            if line_number < len(line_offsets)
            else len(text)
        )
        line = text[line_start:line_end]
        encoded = line.encode("utf-8")
        character_column = len(
            encoded[:byte_column].decode("utf-8")
        )
        return line_start + character_column

    @error_contextualizer(
        stage="ingestion",
        operation="chunking",
    )
    def split_text(
        self,
        text: str,
        file_path: str,
    ) -> List[ValidChunk]:
        """
        Convert Python source code into structure-aware chunks.

        FLOW:
            Source Code
                 |
                 v
             Parse AST
                 |
                 v
          Extract definitions
                 |
                 v
          Calculate offsets
                 |
                 v
          make_chunks()
                 |
                 v
          Accumulate ValidChunks
                 |
                 v
             Return

        Raises:
            ChunkingError: If chunk generation fails.
        """
        if not text.strip():
            return []
        try:
            tree = ast.parse(text)
            line_offsets = self._line_offsets(text)
            chunks = []
            cursor = 0
            structural_nodes = []
            for node in tree.body:
                if isinstance(
                    node,
                    (
                        ast.FunctionDef,
                        ast.AsyncFunctionDef,
                        ast.ClassDef,
                    ),
                ):
                    structural_nodes.append(node)
            for node in structural_nodes:
                # Include decorators in the structural unit.
                first_line = min(
                    [node.lineno]
                    + [
                        decorator.lineno
                        for decorator in node.decorator_list
                    ]
                )
                start = self._to_character_offset(
                    text,
                    line_offsets,
                    first_line,
                    0,
                )
                end = self._to_character_offset(
                    text,
                    line_offsets,
                    node.end_lineno,
                    node.end_col_offset,
                )
                if cursor < start:
                    chunks.extend(
                        make_chunks(
                            text,
                            file_path,
                            cursor,
                            start,
                            self.config,
                        )
                    )
                chunks.extend(
                    make_chunks(
                        text,
                        file_path,
                        start,
                        end,
                        self.config,
                    )
                )
                cursor = end

            # Remaining module-level statements.
            if cursor < len(text):
                chunks.extend(
                    make_chunks(
                        text,
                        file_path,
                        cursor,
                        len(text),
                        self.config,
                    )
                )
            return chunks
        except SyntaxError:
            logger.warning(
                f"Invalid Python syntax in {file_path}. "
                "Falling back to text chunking."
            )
            return self._fallback(text, file_path)
        except Exception as err:
            logger.error(f"Python chunking failed: {err}")
            raise ChunkingError(
                f"Python chunking failed: {str(err)}"
            ) from err

    def _fallback(
        self,
        text: str,
        file_path: str,
    ) -> List[ValidChunk]:
        """
        Fall back to recursive sentence chunking when Python
        source cannot be parsed.
        """
        return SentenceChunking_Strategy(
            self.config
        ).split_text(
            text=text,
            file_path=file_path,
        )
