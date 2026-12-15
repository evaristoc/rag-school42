import logging
from typing import Optional, Dict, Type, cast
from src.config.console import console
from src.errors.domain_errors import IndexerError
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
    ValidDBDirConfig,
    ValidIndexerConfig,
    ValidLexIndexConfig,)
from src.domain.ports.indexer_interface import IIndexerAdapter
from src.infrastructure.pipeline.indexer_lexical import BM25_Adapter
from src.infrastructure.pipeline.ingestors.tokenizers.code_tokenizer import (
                                                    CodeLexicalTokenizer
)
from src.infrastructure.pipeline.ingestors.tokenizers.docs_tokenizer import (
                                                    DocsLexicalTokenizer
)
from src.infrastructure.pipeline.ingestors.tokenizers.all_tokenizer import (
                                                    AllLexicalTokenizer
)


logger = logging.getLogger(__name__)


class GenericStoreFactory:
    _registry: Dict[str, Type[IIndexerAdapter]] = {}

    @classmethod
    def _dict_indexers(
        cls,
        store_type: str,
        indexer_class: Type[IIndexerAdapter]
    ) -> None:
        cls._registry[store_type] = indexer_class

    @classmethod
    @error_contextualizer(stage="ingestion", operation="db_creation")
    def create(cls,
               store: str,
               config: ValidIndexerConfig,
               dbdirs: ValidDBDirConfig,
               content_type: str) -> IIndexerAdapter:
        cls._dict_indexers("lexical", BM25_Adapter)
        logger.debug(config)
        instance: Optional[IIndexerAdapter] = None
        if store == 'lexical' and content_type == 'codepy':
            with console.status("[bold cyan]▶ Creating 'cod' indexer"
                                "adapter...", spinner="dots"):
                instance = BM25_Adapter(dbdirs=dbdirs,
                                        config=cast(ValidLexIndexConfig,
                                                    config),
                                        content_type='codepy',
                                        tokenizer=CodeLexicalTokenizer())
        elif store == 'lexical' and content_type == "doc":
            with console.status("[bold cyan]▶ Creating 'doc'"
                                "indexer adapter...", spinner="dots"):
                instance = BM25_Adapter(dbdirs=dbdirs,
                                        config=cast(ValidLexIndexConfig,
                                                    config),
                                        content_type='doc',
                                        tokenizer=DocsLexicalTokenizer())
        elif store == 'lexical' and content_type == "all":
            with console.status("[bold cyan]▶ Creating 'all'"
                                "indexer adapter...", spinner="dots"):
                instance = BM25_Adapter(dbdirs=dbdirs,
                                        config=cast(ValidLexIndexConfig,
                                                    config),
                                        content_type='all',
                                        tokenizer=AllLexicalTokenizer())
        else:
            raise IndexerError("Fatal: Store is not registered in the"
                               "GenericStoreFactory. "
                               f"Available types: {list(cls._registry.keys())}"
                               )
        return instance
