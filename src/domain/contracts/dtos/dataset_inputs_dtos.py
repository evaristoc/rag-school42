"""
Data Transfer Objects (DTOs) for RAG dataset inputs.

This module defines the Pydantic models used to structure raw and
processed datasets for Retrieval-Augmented Generation (RAG) workflows.
"""
import uuid
from typing import List, Any, Dict
from pydantic import BaseModel, Field, ConfigDict
from src.domain.contracts.dtos.minimal_source_dto import MinimalSource


# Type alias for dataset dictionary structure
RawDatasetDict = Dict[str, List[Dict[str, Any]]]


class UnansweredQuestion(BaseModel):
    """
    Represents an unanswered question item in the RAG dataset.

    This model is used for tracking questions that have been added to the
    dataset but have not yet been paired with an answer and sources.
    """
    model_config = ConfigDict(frozen=True)
    question_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    question: str


class AnsweredQuestion(UnansweredQuestion):
    """
    Represents a fully answered question item in the RAG dataset.

    This model extends UnansweredQuestion to include the final generated
    answer and the source documents used to generate it.
    """
    sources: List[MinimalSource] = Field(default_factory=list)
    answer: str


class RagDataset(BaseModel):
    """
    The primary container for the entire RAG input dataset.

    It holds a collection of questions, which may be either unanswered
    or answered.
    """
    model_config = ConfigDict(frozen=True)
    rag_questions: List[AnsweredQuestion | UnansweredQuestion] = \
        Field(default_factory=list)
