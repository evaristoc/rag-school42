from src.domain.ports.ingestors.lexicaltokenizer_interface import (
    ILexicalTokenizer,
)
from src.infrastructure.pipeline.ingestors.tokenizers.code_tokenizer import (
    CodeLexicalTokenizer
)
from src.infrastructure.pipeline.ingestors.tokenizers.docs_tokenizer import (
    DocsLexicalTokenizer
)


class AllLexicalTokenizer(ILexicalTokenizer):
    def __init__(self) -> None:
        self._code_tokenizer = CodeLexicalTokenizer()
        self._docs_tokenizer = DocsLexicalTokenizer()

    def lextokenize(self, texts: list[str]) -> list[list[str]]:
        code_tokens = self._code_tokenizer.lextokenize(texts)
        docs_tokens = self._docs_tokenizer.lextokenize(texts)
        return [
            list(dict.fromkeys(code + docs))
            for code, docs in zip(code_tokens, docs_tokens)
        ]
