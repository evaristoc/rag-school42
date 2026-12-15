"""
Data Transfer Objects (DTOs) for RAG dataset results.

This module defines the Pydantic models used to structure the results
retrieved from a Retrieval-Augmented Generation (RAG) workflow, including
search results and final answers.
"""
import uuid
from typing import List
from pydantic import BaseModel, Field
from src.domain.contracts.dtos.minimal_source_dto import MinimalSource


class MinimalSearchResults(BaseModel):
    """
    Defines the structure for a minimal set of retrieved search results.

    This model represents a single query result containing the question
    and the sources found during the retrieval phase.
    """
    question_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    question: str
    retrieved_sources: List[MinimalSource]


class MinimalAnswer(MinimalSearchResults):
    """
    Extends MinimalSearchResults to include the final generated answer.

    This model is used when a question has been successfully answered
    by the RAG pipeline.
    """
    answer: str


class StudentSearchResults(BaseModel):
    """
    Represents the results of a search operation performed by a student.

    This model contains a list of minimal search results and the 'k' value
    indicating how many results were retrieved.
    """
    search_results: List[MinimalSearchResults]
    k: int


class StudentSearchResultsAndAnswer(BaseModel):
    """
    Represents the comprehensive results for a student's query.

    This model contains a list of minimal answers and the 'k' value
    indicating the retrieval scope.
    """
    search_results: List[MinimalAnswer]
    k: int
