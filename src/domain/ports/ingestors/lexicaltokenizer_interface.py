from typing import Protocol


class ILexicalTokenizer(Protocol):

    def lextokenize(self, text: str) -> list[list[str]]:
        ...
