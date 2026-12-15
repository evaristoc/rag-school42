"""
Data Transfer Object (DTO) for minimal source information.

This model captures the essential details needed to track a segment of text
(chunk) within a source document, such as file path and character indices.
"""
from pydantic import BaseModel, ConfigDict, model_validator


class MinimalSource(BaseModel):
    """
    Represents a minimal source chunk.

    Attributes:
        file_path: The full path to the source file.
        first_character_index: The starting character index of the chunk.
        last_character_index: The ending character index of the chunk.
    """
    model_config = ConfigDict(frozen=True)
    file_path: str
    first_character_index: int
    last_character_index: int

    @model_validator(mode="after")
    def validate_character_bounds(self) -> "MinimalSource":
        """
        Validates that the last character index is greater than or equal to
        the first.

        Raises:
            ValueError: if last_character_index is less than
            first_character_index.
        """
        if self.last_character_index < self.first_character_index:
            raise ValueError(
                "last_character_index must be greater than "
                "or equal to first_character_index."
            )
        return self
