import os
import sys
import traceback
import logging
import time
from pathlib import Path
from tqdm import tqdm
from tqdm.contrib.logging import logging_redirect_tqdm
from typing import Set, Optional, List, Dict, Tuple
from src.errors.base_errors import ErrorContext
from src.errors.domain_errors import (
    DocumentReadError,
    EmptyCorpusError,
)
from src.domain.ports.ingestors.doc_loader_interface import (RawDocument,
                                                             IDocumentLoader)
from src.domain.contracts.mapping import FExtension

logger = logging.getLogger(__name__)


class DocumentLoader(IDocumentLoader):

    def __init__(self) -> None:
        self.skipped_files: List[Dict[str, str]] = []  # Failure manifest

    def _set_allowed_ext(self) -> Set:
        allowed_extensions: set[str] = set()
        for member in FExtension:
            # Get the key string (e.g., 'codepy')
            key = getattr(member, 'name', str(member)).lower().strip()
            # Look up the list of real extensions inside the FExtension
            # mapping dictionary
            # (e.g., FExtension['codepy'] -> ['.py'])
            if isinstance(FExtension, dict) and key in FExtension:
                ext_list = FExtension[key]
            elif hasattr(FExtension, '__getitem__'):
                try:
                    ext_list = FExtension[member]
                except Exception as err:
                    error_details = traceback.format_exc()
                    logger.warning(f"{self.__class__.__name__}"
                                   f"{sys._getframe().f_code.co_name}:"
                                   f"{err} - {error_details}")
                    ext_list = getattr(member, 'value', [])
            else:
                ext_list = getattr(member, 'value', [])
            # Add the raw dot extensions (.py, .cu) to our active search set
            if isinstance(ext_list, (list, set, tuple)):
                allowed_extensions.update(str(ext).lower().strip()
                                          for ext in ext_list
                                          )
            else:
                allowed_extensions.add(str(ext_list).lower().strip())
        return allowed_extensions

    def load_directory(self,
                       source_dir: str,
                       max_depth: Optional[int] = None) -> List[RawDocument]:
        """Ingests text documents, applies Enum safety guards."""
        start_time = time.perf_counter()
        logger.info("[START]>>> Loading source directory'%s' <<<", source_dir)
        raw_corpus: List[RawDocument] = []
        self.skipped_files.clear()
        allowed_extensions = self._set_allowed_ext()
        files_to_process: List[Tuple[str, str, str]] = []
        logger.debug("[dependencies] Python is searching for these EXACT"
                     f"extensions: {allowed_extensions}")
        start_time = time.perf_counter()
        base_depth = source_dir.rstrip(os.path.sep).count(os.path.sep)
        # Read files and apply our Extension Enum Filter Guardrail
        for root, dirs, files in os.walk(source_dir):
            if files:
                logger.debug(f"[objects] Found folder '{root}' "
                             f"containing files like: {files[:3]}")
            # Optional depth gate check
            if max_depth is not None:
                current_depth = root.rstrip(os.path.sep).count(os.path.sep) -\
                    base_depth
                if current_depth > max_depth:
                    # Clear out subdirectories list in-place to prevent os.walk
                    # from descending deeper
                    dirs.clear()
                    continue
            for filename in files:
                file_ext = os.path.splitext(filename)[1].lower()
                # Skip files that do not match our strict format Enums
                if file_ext in allowed_extensions:
                    files_to_process.append((root, filename, file_ext))
        with logging_redirect_tqdm():
            for root, filename, file_ext in tqdm(
                files_to_process,
                total=len(files_to_process),
                desc="Loading raw documents",
                unit=" files",
                ncols=105,
                leave=True,
                bar_format=("{desc}: {percentage:3.0f} %|{bar}| "
                            "{n_fmt}/{total_fmt} [{elapsed}<{remaining}, "
                            "{rate_fmt}]"),):
                full_file_path = Path(os.path.join(root, filename)).as_posix()
                try:
                    with open(full_file_path,
                              "r",
                              encoding="utf-8",
                              errors="replace") as f:
                        # Simple line-by-line chunking strategy for testing
                        # lines = [line.strip() for line in f if line.strip()]
                        content = f.read()
                    doc = RawDocument(
                        filename=filename,
                        filepath=full_file_path,
                        extension=file_ext,
                        text_content=content
                    )
                    raw_corpus.append(doc)
                except OSError as err:
                    raise DocumentReadError(
                        f"Failed to read document at '{full_file_path}':"
                        f" {repr(err)} : {err.__cause__}",
                        errcontext=ErrorContext(
                            stage="loading",
                            operation="read_document",
                            source=full_file_path,
                            data={
                                "extension": file_ext,
                            },
                        )
                    ) from err
        duration = time.perf_counter() - start_time
        logger.info("[SUCCESS]   >>> Loading operation completed."
                    "Loading took %.4f seconds", duration)
        if not raw_corpus:
            raise EmptyCorpusError(
                            "No valid text documents matching extensions "
                            f"{allowed_extensions} found in '{source_dir}'.",
                            errcontext=ErrorContext(
                                stage="loading",
                                operation="build_corpus",
                                source=source_dir,
                                data={
                                    "allowed_extensions": sorted(
                                        allowed_extensions
                                        ),
                                },
                            )
                        )
        logger.info("[SUMMARY]   >>> Extracted "
                    f"{len(raw_corpus)} discrete document"
                    "chunks for tracking.")
        if self.skipped_files:
            logger.warning(
                f"Warning: Skipped {len(self.skipped_files)} file(s). Review "
                "logs above for details."
            )
        return raw_corpus
