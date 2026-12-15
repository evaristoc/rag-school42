"""
Validation and configuration contracts for the RAG pipeline.

This module defines Pydantic models that enforce schema and business logic
for various components of the pipeline (chunking, retrieval, generation,
etc.). These contracts ensure that all downstream services receive valid
and predictable configuration data.
"""
from pathlib import Path
from typing import Optional, Self
from pydantic import (BaseModel,
                      Field,
                      field_validator,
                      model_validator,
                      ConfigDict)


class ValidChunkerConfig(BaseModel):
    """
    Contract defining parameters for the text chunking process.

    This ensures that the chunking configuration adheres to sensible limits
    (e.g., chunk overlap must be less than the chunk size).
    """
    model_config = ConfigDict(frozen=True)
    chunk_size: int = Field(...,
                            gt=10,
                            le=2000,
                            description="Chunk size in tokens/characters.")
    chunk_overlap: float = Field(...,
                                 ge=0.0,
                                 le=0.5,
                                 description="Overlap between chunks.")

    @model_validator(mode="after")
    def validate_overlap_bounds(self) -> Self:
        """
        Ensures that chunk_overlap is strictly less than chunk_size.

        Raises:
            ValueError: If the overlap is greater than or equal to the chunk
            size.

        Returns:
            Self: The validated chunk configuration instance.
        """
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError(
                "[Contract Failure] chunk_overlap"
                f"({self.chunk_overlap}) must be strictly less than"
                f"chunk_size ({self.chunk_size})."
            )
        return self


class ValidRetrievalConfig(BaseModel):
    """
    Contract defining configuration for the retrieval subsystem.

    This enforces constraints on the number of results and the parameters
    for Re-ranking and Cross-Encoder models.
    """
    model_config = ConfigDict(frozen=True)
    k: int = Field(...,
                   gt=0,
                   le=100,
                   description="Number of retrieved results (top-k).")
    times_k: float = Field(
        default=1.0,
        ge=1.0,
        le=4.0,
        description="Number of times of actual retrieved results (k*times_k).")
    rrf_k: int = Field(...,
                       ge=1,
                       le=1000,
                       description="""
                       Controls the blend ratio for Reciprocal Rank Fusion
                       (RRF).
                       Higher values increase the gap penalty between scores.
                       """)
    rrf_weights: list[float] = Field(default=[],
                                     description="weights of indexers during"
                                     "fusion")
    ce_use: bool = Field(default=False, description="Use crossencoder")
    ce_model: str = Field(...,
                          description="The name of the cross-encoder"
                          " model to use.")
    ce_min_pool_size: int = Field(...,
                                  ge=1,
                                  le=100,
                                  description="Minimum pool size for cross"
                                  " encoding.")

    @field_validator("rrf_weights", mode="before")
    @classmethod
    def transform_to_list(cls, raw: str) -> list[str]:
        return raw.split(",")


class ValidDocProcConfig(ValidChunkerConfig):
    """
    Contract for document processing settings.

    Inherits chunking rules and adds a configuration for directory
    traversal depth.
    """
    max_depth: Optional[int] = Field(default=None,
                                     description="Maximum directory traversal"
                                     " depth.")

    @field_validator("max_depth")
    @classmethod
    def enforce_non_negative_int(cls, v: int | None) -> int | None:
        """
        Validates that max_depth is either None or a non-negative integer.

        Args:
            v: The requested maximum depth.

        Returns:
            The validated depth.

        Raises:
            ValueError: If the depth is a negative integer.
        """
        if v is None:
            return v
        if not isinstance(v, int) or v < 0:
            raise ValueError("[Contract Failure] Value Error - "
                             "max_depth should be a non-negative integer.")
        return v


class ValidDBDirConfig(BaseModel):
    """
    Contract defining directory paths for database operations.

    Enforces path existence and provides default directory paths if
    inputs are missing.
    """
    model_config = ConfigDict(frozen=True)
    source_dir: Optional[str] = Field(default=None, description="Path to"
                                      " input documents.")
    storage_dir: Optional[str] = Field(default=None, description="Path to"
                                       " databases or output directory.")

    @field_validator("source_dir", mode="before")
    @classmethod
    def set_default_source_dir(cls, v: Optional[str]) -> str:
        """Sets a default source directory if none is provided."""
        return v if v is not None else "data/raw/vllm-0.10.1"

    @field_validator("storage_dir", mode="before")
    @classmethod
    def set_default_storage_dir(cls, v: Optional[str]) -> str:
        """Sets a default storage directory if none is provided."""
        return v if v is not None else "data/processed"

    @field_validator("source_dir")
    @classmethod
    def validate_directory(cls, v: str) -> str:
        """
        Ensures the provided source directory exists and is a directory.

        Args:
            v: The source directory path string.

        Returns:
            str: The validated directory path.

        Raises:
            ValueError: If the directory does not exist or is not a directory.
        """
        if not Path(v).exists() or not Path(v).is_dir():
            raise ValueError(f"Invalid directory: {v}")
        return v


class ValidIndexerConfig(BaseModel):
    """
    Contract defining general configuration for the indexer component.

    Note: This class serves as a placeholder for complex indexer
    configurations.
    """
    model_config = ConfigDict(frozen=True)
    # ... Placeholder for actual indexer configuration fields ...


class ValidLexIndexConfig(ValidIndexerConfig):
    """
    Contract defining specific parameters for the Lexical Indexer.

    This controls how token frequency and document length are normalized
    during indexing.
    """
    lex_b: float = Field(...,
                         gt=0.0,
                         le=1.0,
                         description="Document Length Normalization factor.")
    lex_k1: float = Field(...,
                          gt=0.5,
                          le=2.0,
                          description="Term Frequency Saturation factor.")
    lex_stopword: Optional[str] = Field(default=None,
                                        description="A string containing"
                                        " common stop words.")


class ValidGeneratorConfig(BaseModel):
    """
    Contract defining configuration for the language model
    generation interface.
    """
    api_base: Optional[str] = None
    llm_model: Optional[str] = None
    api_key: Optional[str] = None
    model_type: Optional[str] = None


class ValidBatchDirsConfig(BaseModel):
    """
    Contract defining file paths and output directories for batch processing.

    This structure manages the paths for datasets used in training/testing
    and the resulting output directories.
    """
    model_config = ConfigDict(frozen=True)
    dataset_path_u: Optional[str] = Field(
        default=None,
        description="Path to the Unanswered Questions code or docs dataset."
        )
    save_directory_u: Optional[str] = Field(
        default=None,
        description="Path where search results for U dataset are saved."
        )
    dataset_path_a: Optional[str] = Field(
        default=None,
        description="Path to the Answered Questions code or docs dataset."
        )
    save_directory_a: Optional[str] = Field(
        default=None,
        description="Path where search results and answers for A"
        " dataset are saved."
        )
    student_results: Optional[str] = Field(
        default=None,
        description="Path for student model results/output."
        )
    ground_truth: Optional[str] = Field(
        default=None,
        description="Path to the authoritative answer dataset."
        )

    @field_validator("dataset_path_u", mode="before")
    @classmethod
    def set_default_dataset_path_u(cls, v: Optional[str]) -> str:
        """Sets a default dataset path for Unanswered Questions."""
        return v\
            if v is not None\
            else "data/datasets/UnansweredQuestions/dataset_code_public.json"

    @field_validator("save_directory_u", mode="before")
    @classmethod
    def set_default_save_directory_u(cls, v: Optional[str]) -> str:
        """Sets a default output directory for Unanswered Questions."""
        return v\
            if v is not None\
            else "data/output/search_results/UnansweredQuestions"

    @field_validator("dataset_path_a", mode="before")
    @classmethod
    def set_default_dataset_path_a(cls, v: Optional[str]) -> str:
        """Sets a default dataset path for Answered Questions."""
        outdir: str = "data/output/search_results/UnansweredQuestions"
        outp: str = outdir + "/dataset_code_public.json"
        return v if v is not None else outp

    @field_validator("save_directory_a", mode="before")
    @classmethod
    def set_default_save_directory_a(cls, v: Optional[str]) -> str:
        """Sets a default output directory for Answered Questions."""
        return v\
            if v is not None\
            else "data/output/search_results_and_answer/UnansweredQuestions"

    @field_validator("student_results", mode="before")
    @classmethod
    def set_default_student_results(cls, v: Optional[str]) -> str:
        """Sets a default path for student results."""
        outdir: str = "data/output/search_results/UnansweredQuestions"
        outp: str = outdir + "/dataset_code_public.json"
        return v if v is not None else outp

    @field_validator("ground_truth", mode="before")
    @classmethod
    def set_default_ground_truth(cls, v: Optional[str]) -> str:
        """Sets a default path for ground truth answers."""
        return v\
            if v is not None\
            else "data/datasets/AnsweredQuestions/dataset_code_public.json"

    @field_validator("dataset_path_u")
    @classmethod
    def dataset_path_u_exists(cls, v: str) -> str:
        """
        Validates that the dataset path for Unanswered Questions points
        to an existing file.

        Raises:
            ValueError: If the specified file does not exist.
        """
        path = Path(v)
        if not path.exists():
            raise ValueError(f"Unanswered Dataset file not found: {v}")
        return str(path.absolute())


class ValidAppEntriesConfig(BaseModel):
    """
    Master contract for all pipeline configurations.

    This model acts as an assembler, accepting flat configuration fields and
    structuring them into nested, validated sub-configuration objects
    (e.g., 'cod', 'doc', 'a', 'b', etc.).
    """
    cod: ValidDocProcConfig
    doc: ValidDocProcConfig
    all: ValidDocProcConfig
    dbdirs: ValidDBDirConfig
    a: ValidLexIndexConfig
    b: ValidLexIndexConfig
    c: ValidLexIndexConfig
    retrievers: ValidRetrievalConfig
    generators: ValidGeneratorConfig
    datasetdirs: ValidBatchDirsConfig

    @model_validator(mode='before')
    @classmethod
    def assemble_sub_configs(cls, data: dict) -> dict:
        """
        Intercepts flat input dictionary and groups them into their
        respective nested sub-config formats.

        If a sub-config is not explicitly provided, default values derived
        from flat inputs are used to construct the nested object.
        """
        if "cod" not in data:
            data["cod"] = {
                "chunk_size": data.get("cod_chunk_size"),
                "chunk_overlap": data.get("cod_chunk_overlap"),
                "max_depth": data.get("max_depth")
            }
        if "doc" not in data:
            data["doc"] = {
                "chunk_size": data.get("doc_chunk_size"),
                "chunk_overlap": data.get("doc_chunk_overlap"),
                "max_depth": data.get("max_depth")
            }
        if "all" not in data:
            data["all"] = {
                "chunk_size": data.get("all_chunk_size"),
                "chunk_overlap": data.get("all_chunk_overlap"),
                "max_depth": data.get("max_depth")
            }
        if "dbdirs" not in data:
            data["dbdirs"] = {
                "source_dir": data.get("source_dir"),
                "storage_dir": data.get("storage_dir")
            }
        if "a" not in data:
            data["a"] = {
                "lex_b": data.get("a_lex_b"),
                "lex_k1": data.get("a_lex_k1"),
                "lex_stopword": data.get("a_lex_stopword")
            }
        if "b" not in data:
            data["b"] = {
                "lex_b": data.get("b_lex_b"),
                "lex_k1": data.get("b_lex_k1"),
                "lex_stopword": data.get("b_lex_stopword")
            }
        if "c" not in data:
            data["c"] = {
                "lex_b": data.get("c_lex_b"),
                "lex_k1": data.get("c_lex_k1"),
                "lex_stopword": data.get("c_lex_stopword")
            }
        if "retrievers" not in data:
            data["retrievers"] = {
                "k": data.get("k"),
                "times_k": data.get("times_k"),
                "rrf_k": data.get("rrf_k"),
                "rrf_weights": data.get("rrf_weights"),
                "ce_use": data.get("ce_use"),
                "ce_model": data.get("ce_model"),
                "ce_min_pool_size": data.get("ce_min_pool_size")
            }
        if "generators" not in data:
            data["generators"] = {
                "api_base": data.get("api_base"),
                "llm_model": data.get("llm_model"),
            }
        if "datasetdirs" not in data:
            data["datasetdirs"] = {
                "dataset_path_u": data.get("dataset_path_u"),
                "save_directory_u": data.get("save_directory_u"),
                "dataset_path_a": data.get("dataset_path_a"),
                "save_directory_a": data.get("save_directory_a"),
                "student_results": data.get("student_results"),
                "ground_truth": data.get("ground_truth"),
            }
        return data
