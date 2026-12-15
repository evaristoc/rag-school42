from typing import List, Dict
from src.domain.contracts.validation.valid_inputfolder import (
                                                ValidDocProcConfig)
from src.infrastructure\
    .pipeline.ingestors.chunking_strategies.langchunking_strategies import (
                                                CodeChunking_Strategy,
                                                SentenceChunking_Strategy,
                                                MarkdownChunking_Strategy,
                                                )
from src.domain.contracts.dtos.valid_chunk_dto import ValidChunk
from src.domain.ports.ingestors.chunker_interface import IChunker
from src.domain.contracts.mapping import FType, FExtension


class ChunkerService:
    def __init__(self, procsconfigs: Dict[str, ValidDocProcConfig]) -> None:
        self._configs = procsconfigs
        self._strategies = self._dict_strategies()
        self._default_strategy = SentenceChunking_Strategy(
            config=self._configs['doc'])

    def chunk_file(self,
                   text: str,
                   file_path: str,
                   extension: str) -> List[ValidChunk]:
        # select the corresponding strategy
        strategy = self._strategies.get(extension.lower(),
                                        self._default_strategy)
        return strategy.split_text(text, file_path)

    def _dict_strategies(self) -> Dict[str, IChunker]:
        # Flattening the FExtension mapping into a direct
        # extension lookup table
        strategy_registry: Dict[str, IChunker] = {}

        # # Code strategies
        python_strategy = CodeChunking_Strategy(language="python",
                                                config=self._configs["cod"])
        cpp_strategy = CodeChunking_Strategy(language="cpp",
                                             config=self._configs["cod"])
        bash_strategy = CodeChunking_Strategy(language="bash",
                                              config=self._configs["cod"])
        docker_strategy = CodeChunking_Strategy(language="dockerfile",
                                                config=self._configs["cod"])

        # # Documentation strategies
        markdown_strategy = MarkdownChunking_Strategy(
                                            config=self._configs["doc"])
        default_sentence_strategy = SentenceChunking_Strategy(
                                            config=self._configs["doc"])

        # Populate lookup table using your FExtension definitions
        if FExtension.get(FType.CODEPY, None):
            for ext in FExtension[FType.CODEPY]:
                strategy_registry[ext.lower()] = python_strategy
        if FExtension.get(FType.CODECU, None):
            for ext in FExtension[FType.CODECU]:
                strategy_registry[ext.lower()] = cpp_strategy
        if FExtension.get(FType.CODESH, None):
            for ext in FExtension[FType.CODESH]:
                strategy_registry[ext.lower()] = bash_strategy
        if FExtension.get(FType.CODEDCK, None):
            for ext in FExtension[FType.CODEDCK]:
                strategy_registry[ext.lower()] = docker_strategy
        if FExtension.get(FType.DOC, None):
            for ext in FExtension[FType.DOC]:
                if ext == '.md':
                    strategy_registry[ext.lower()] = markdown_strategy
                else:
                    # Other doc types (.txt, .toml, etc.) fall back
                    # to sentence or text chunking
                    strategy_registry[ext.lower()] = default_sentence_strategy
        return strategy_registry
