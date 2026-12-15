"""
Data Transfer Object (DTO) for Indexing Payload.

This model represents the standardized data structure (chunk) that is
passed to the indexing components of the RAG pipeline.
"""
from typing import Dict, Any
from pydantic import Field
from src.domain.contracts.dtos.valid_chunk_dto import ValidChunk


class IndexPayload(ValidChunk):
    """
    The unified data structure that flows into indexers.

    Inherits from ValidChunk and adds specific fields necessary for
    indexing operations.
    """
    chunk_id: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
