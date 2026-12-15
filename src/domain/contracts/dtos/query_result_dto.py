"""
Data Transfer Object (DTO) for Query Result.

This model serves as an immutable domain entity representing a normalized
search hit across any configured indexer within the RAG system.
"""
from src.domain.contracts.dtos.valid_chunk_dto import ValidChunk


class QueryResult(ValidChunk):
    """
    Represents a normalized search hit.

    This object holds the details of a specific chunk retrieved from an
    indexer, including its unique identifier and its relevance score.
    """
    chunk_id: str
    score: float
