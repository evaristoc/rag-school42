import os

def verify_disk_outputs(base_output_dir: str) -> None:
    """Asserts that index output artifacts were correctly written to disk."""
    bm25_path = os.path.join(base_output_dir, "bm25")
    chroma_path = os.path.join(base_output_dir, "chroma")
    
    assert os.path.exists(bm25_path), f"BM25 directory missing at {bm25_path}"
    assert os.path.exists(chroma_path), f"Chroma directory missing at {chroma_path}"
    assert len(os.listdir(bm25_path)) > 0, "BM25 directory is empty"