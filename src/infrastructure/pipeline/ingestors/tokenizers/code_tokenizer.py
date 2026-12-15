import re
from bm25s.tokenization import Tokenizer
from src.domain.ports.ingestors.lexicaltokenizer_interface import (
    ILexicalTokenizer,
)


_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else",
    "of", "in", "on", "to", "for", "with", "by", "as", "is",
    "it", "this", "that", "these", "those", "be", "are", "was",
    "were", "from", "at", "into", "your", "you", "we", "our",
    "i", "me", "my", "do", "does", "did", "have", "has", "had",
    "can", "will", "would", "should",
}
_CAMEL_RE = re.compile(
    r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|_"
)
_SPLIT_RE = re.compile(r"[^A-Za-z0-9_]+")


class CodeLexicalTokenizer(ILexicalTokenizer):

    def __init__(self) -> None:
        self._tokenizer = Tokenizer(
            lower=False,
            splitter=self._tokenize_func,
            stopwords=_STOPWORDS,
            stemmer=None,
        )

    def lextokenize(self, texts: list[str]) -> list[list[str]]:
        return self._tokenizer.tokenize(
            texts,
            return_as="string",
            show_progress=False,
        )

    def _tokenize_func(self, text: str) -> list[str]:
        if not text:
            return []
        tokens: list[str] = []
        for part in _SPLIT_RE.split(text):
            if not part:
                continue
            if len(part) >= 2:
                tokens.append(part)
                tokens.append(part.lower())
            # Split snake_case and camelCase
            for sub in _CAMEL_RE.split(part):
                if len(sub) >= 2:
                    tokens.append(sub)
                    tokens.append(sub.lower())
        return list(dict.fromkeys(tokens))
