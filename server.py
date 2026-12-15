from fastapi import FastAPI, Query
from typing import Optional
from src.config.setup import setup
from src.application.cli import AppCLI

# call this: uvicorn server:app --reload --port 8000

# Import your core functions or Fire class from your module
# Example: from my_module import search_index, process_query, etc.

app = FastAPI(title="Hybrid RAG API")
setup()
rag = AppCLI()


@app.get("/index")
def index_function(
    chunk_size: int = Query(1000, description="chunk size")
        ) -> dict[str, str]:
    print(chunk_size)
    rag.index(chunk_size)
    return {"status": "success",
            "message":
                f"Successfully indexed with chunk size {chunk_size}"}


@app.get("/search")
def search_function(
    query: str = Query("", description="query"),
    k: int = Query(10, description="top_k")
        ) -> dict[str, str]:
    rag.search(query, k)
    return {"status":
            "success",
            "message":
                f"Successfully searched {k} documents for query '{query}'"}


@app.get("/answer")
def answer_function(
    query: str = Query("", description="query"),
    k: int = Query(10, description="top_k")
        ) -> dict[str, str]:
    """
    Example on the command line
    curl -G 'http://127.0.0.1:8000/answer' \
    --data-urlencode 'query=Where are the main python modules?' \
    --data-urlencode 'k=10' 
    """
    rag.answer(query, k)
    return {"status":
            "success",
            "message":
                f"Successfully answered query '{query}'"}


@app.get("/search_dataset")
def search_dataset_function(
    dataset_path: str = Query(
        "data/datasets/UnansweredQuestions/dataset_code_public.json",
        description="dataset path"),
    save_directory: str = Query(
        "data/output/search_results/UnansweredQuestions",
        description="dataset path"),
    k: int = Query(10, description="top_k")
        ) -> dict[str, str]:
    rag.search_dataset(k, dataset_path, save_directory)
    return {"status":
            "success",
            "message":
                ("Successfully searched "
                 f"{k} documents from '{dataset_path}' dataset")}


@app.get("/answer_dataset")
def answer_dataset_function(
    student_search_results_path: str = Query(
        "data/output/search_results/UnansweredQuestions/dataset_code_public.json",
        description="dataset path"),
    save_directory: str = Query(
        "data/output/search_results/AnsweredQuestions",
        description="dataset path"),
    k: int = Query(10, description="top_k")
        ) -> dict[str, str]:
    rag.answer_dataset(student_search_results_path, save_directory)
    return {"status":
            "success",
            "message":
                f"Successfully answered queries from {student_search_results_path}"}


@app.get("/evaluate")
def evaluate_function(
    student_search_results_path: str = Query(
        "data/output/search_results/UnansweredQuestions/dataset_code_public.json",
        description="student search results path"),
    dataset_path: str = Query(
        "data/datasets/AnsweredQuestions/dataset_code_public.json",
        description="dataset path")
        ) -> dict[str, str]:
    rag.evaluate(student_search_results_path, dataset_path)
    return {"status":
            "success",
            "message":
                f"Successfully evaluated documents for {student_search_results_path} results"}