"""
Data Transfer Object (DTO) for Valid Chunk.

This model extends MinimalSource to include the actual text content of the
chunk.
It enforces strict validation to ensure the text content aligns perfectly
with the character boundaries specified in the source.
"""
from pydantic import model_validator
from src.domain.contracts.dtos.minimal_source_dto import MinimalSource


class ValidChunk(MinimalSource):
    """
    Represents a valid chunk of text extracted from a source document.

    This chunk includes positional metadata (file_path, character indices)
    and the actual text content, ensuring data integrity throughout the RAG
    pipeline.
    """
    text: str

    @model_validator(mode="after")
    def validate_character_bounds(self) -> "ValidChunk":
        """
        Validates that the chunk's text length matches its positional span.

        This check prevents "boundary drift" where the actual text content
        does not exactly cover the characters specified by the source indices.

        Returns:
            ValidChunk: The validated chunk object.

        Raises:
            ValueError: If the length of the text does not match the
            calculated span.
        """
        expected_length =\
            self.last_character_index - self.first_character_index
        if len(self.text) != expected_length:
            raise ValueError(
                f"Text length ({len(self.text)}) does not match"
                "the character span "
                f"distance ({expected_length}). Boundary drift detected."
            )
        return self
