from bm25s.tokenization import Tokenizer
from src.domain.ports.ingestors.lexicaltokenizer_interface import (
    ILexicalTokenizer,
)


class DocsLexicalTokenizer(ILexicalTokenizer):

    def __init__(self) -> None:
        self._tokenizer = Tokenizer(
            stopwords="en",
            stemmer=None,
            lower=True
        )

    def lextokenize(self, texts: list[str]) -> list[list[str]]:
        return self._tokenizer.tokenize(
            texts,
            return_as="string",
            show_progress=False,
        )
