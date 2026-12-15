"""
Data Transfer Object (DTO) for Raw Document.

This dataclass serves as a lightweight container to hold the necessary
metadata and content of a document as it is read from the source.
"""
from dataclasses import dataclass


@dataclass
class RawDocument:
    """
    Represents a document before further processing.

    This container matches the structure expected by the PipelineManager
    and stores essential file information and the full raw text content.
    """
    filename: str
    filepath: str
    extension: str
    text_content: str
