from typing import TypedDict, Optional, Mapping, Any, Literal

ErrorContextKey = Literal["stage",
                          "operation",
                          "function_name",
                          "class_name",
                          "file_name",
                          "data",
                          "source"]


# total=False made ALL the fields unrequired by default, notf what I want.
# class ErrorContext(TypedDict, total=False):
class ErrorContext(TypedDict, total=False):
    """
    Structured diagnostic errcontext attached to application errors.

    ErrorContext describes WHERE and HOW an error occurred during execution.
    It provides contextual information for debugging, logging, and error
    translation without defining the semantic meaning of the error itself.

    The exception type and message should communicate WHAT went wrong;
    ErrorContext should communicate the execution context in which it happened.

    Fields:
        stage (str):
            The pipeline or execution stage in which the error occurred.
            This represents an application-level execution boundary or phase,
            such as "load", "parse", "validate", "embed", or "store".

        operation (str):
            The logical operation being performed when the error occurred.
            Prefer describing the application operation rather than its
            implementation detail.
            Examples: "load_document", "validate_ingestion_request",
            "generate_embeddings", "store_vectors".

        source (str, optional):
            The resource, input, or external system associated with the error.
            Depending on the operation, this may be a file path, dataset ID,
            document identifier, adapter, index, URL, or other resource
            identifier.

        data (Mapping[str, Any], optional):
            Additional structured diagnostic information relevant to the error.
            Use this for safe, bounded metadata that helps diagnose the
            failure,
            rather than for the semantic description of the error.
            Examples: {"document_count": 42}, {"index_dimension": 768},
            {"embedding_dimension": 1536}.

            Do not include sensitive information, credentials, or unnecessarily
            large/raw input payloads.

        class_name (str, optional):
            The Python class in which the failure occurred. This is technical
            debugging metadata and should normally be populated automatically
            rather than manually by application code.

        function_name (str, optional):
            The Python function or method in which the failure occurred.
            This is technical debugging metadata and should normally be
            populated automatically.

        file_name (str, optional):
            The source file associated with the failure. This is technical
            debugging metadata and should normally be populated automatically.
    """

    stage: str
    operation: str
    source: str
    data: Mapping[str, Any]
    class_name: str
    function_name: str
    file_name: str


class AppError(Exception):
    def __init__(self,
                 message: str,
                 *,
                 errcontext: Optional[ErrorContext] = None) -> None:
        super().__init__(message)
        self.errcontext: ErrorContext = errcontext or {}
