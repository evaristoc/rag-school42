from src.errors.base_errors import AppError


class DomainException(AppError):
    ...


class InfrastructureError(AppError):
    ...


class AppUnhandledException(AppError):
    ...


class AppConfigurationError(DomainException):
    ...


class EmptyCorpusError(DomainException):
    """Raised when scanning yields zero valid documents matching allowed
    extensions.
     It is a high-level policy violation (0 documents found --> abort
     pipeline). This is a business rule too.
    """
    pass


class DocumentSourceNotFoundError(DomainException):
    """Raised when the specified source directory does
    not exist or is inaccessible."""
    pass


# --- Data Loading ---
class DatasetError(InfrastructureError):
    """Base exception for evaluation dataset loading, parsing,
    or validation failures.
    InfrastructureError because reading a file from disk and parsing
    raw JSON strings is an interaction with the external filesystem.
    It is not as DocumentNotFound: it happends AFTER that was checked.
    """
    pass


class DatasetParseError(DatasetError):
    """Raised when the dataset JSON is malformed or fails Pydantic schema
    validation."""
    pass


# --- Ingestions ---


class IngestionError(InfrastructureError):
    """Base exception for all document loading and ingestion operations."""
    pass


# ------ loader


class DocumentReadError(IngestionError):
    """Raised when reading or parsing a specific file fails."""
    pass

# ------ chunker


class ChunkingError(IngestionError):
    """Raised at the Adapter Boundary (concrete Chunker strategy)
    when vendor-specific splitters, tokenizers, or AST parsers fail.
    """
    pass


class PayloadError(IngestionError):
    """Raised at the Adapter Boundary (concrete Chunker strategy)
    when vendor-specific splitters, tokenizers, or AST parsers fail.
    """
    pass

# ------ processor


class DocumentProcessingError(IngestionError):
    """"""
    pass


# --- Indexers (summarized as Retrievers) Translations ---

class IndexerError(InfrastructureError):
    pass


class EnsembleRetrievalError(IndexerError):
    pass


class LexicalStoreError(IndexerError):
    pass


class LexicalStoreIndexingError(LexicalStoreError):
    """Raised when tokenization or fitting the BM25 index fails."""
    pass


class LexicalStoreSaveError(LexicalStoreError):
    """Raised when serializing the BM25 matrix or registry to disk fails."""
    pass


class LexicalStoreLoadError(LexicalStoreError):
    """Raised when deserializing the BM25 matrix or registry
    from disk fails."""
    pass


class LexicalStoreQueryError(LexicalStoreError):
    """Raised when executing lexical retrieval or mapping hits fails."""
    pass


# --- LLM Translations ---
class LanguageModelError(InfrastructureError):
    pass


class LanguageModelGenerationError(LanguageModelError):
    """Raised when inference execution fails inside the framework
    or vendor runtime."""
    pass


class LanguageModelMiddlewareError(LanguageModelError):
    """Raised when the LLM produces an empty, malformed, or invalid payload.
    Failure while executing/communicating through DSPy"""
    pass


class LanguageModelResponseError(LanguageModelError):
    """Raised when the LLM produces an empty, malformed, or invalid payload."""
    pass


class LLMEngineHealthCheckError(LanguageModelError):
    """Boundary exception raised when the Ollama health check client fails."""
    pass


class LLMEngineConnectionError(LLMEngineHealthCheckError):
    """Raised when the Ollama server is unreachable or times out."""
    pass


class LLMEngineHTTPError(LLMEngineHealthCheckError):
    """Raised when the Ollama server responds with a non-200 status code."""
    pass
