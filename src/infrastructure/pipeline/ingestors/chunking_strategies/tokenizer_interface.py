from typing import Any


# TODO check this - is it a protocol? is it actually required
class ITokenizerProvider:
    """
    LlamaIndex's native splitters—like SentenceSplitter and
    CodeSplitter—rely fundamentally on token counting to define
    chunk boundaries when configured for token-based limits.
    They explicitly require a tokenizer function callable (e.g.,
    matching a text-to-tokens signature) passed directly into
    their parameters.
    Because your architecture strictly enforces dependency injection
    and clean domain boundaries, your strategy classes couldn't just
    reach out globally or instantiate a heavy Hugging Face tokenizer
    internally. ITokenizerProvider was introduced as an interface
    wrapper (a port) to bridge that gap. It safely carried the required
    tokenizer callable from the outer assembly layer through the service
    down into LlamaIndex's underlying components without letting external
    framework constraints leak directly into your core business models.

    A value has not to be assigned. If passed to the llama chunkers as
    None, as long it is well defined as callable, llama will fall back
    to its own internal tokenizers (eg. tiktoken encodings) or internal
    length approximations.
    """

    @property
    def tokenizer(self) -> Any:
        ...
