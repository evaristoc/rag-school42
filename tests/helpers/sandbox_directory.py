import os
from pathlib import Path
import shutil
# ---------------------------------------------------------------------------
# Sandbox Test Target Generation
# ---------------------------------------------------------------------------
# Directory structure definition (Up to 5 levels deep)
FILES_TO_CREATE = {
    # --- Level 1: Root ---
    "README.md": "# Mock Project\nSynthetic codebase for RAG pipeline testing.",
    "config.toml": "[settings]\nmax_tokens = 512\nengine = 'vllm'",
    "installer.exe": "BINARY_DATA_EXE",  # SHOULD BE SKIPPED
    "build.log": "2026-08-12 LOG ITEM",   # SHOULD BE SKIPPED

    # --- Level 2: src/ ---
    "src/app.py": "def main():\n    print('Initializing RAG app')",
    "src/deploy.sh": "#!/bin/bash\necho 'Deploying container...'",
    "src/app.pyc": "BYTECODE_DATA",      # SHOULD BE SKIPPED

    # --- Level 3: src/core/ ---
    "src/core/engine.py": "class InferenceEngine:\n    def run(self):\n        return 'token_output'",
    "src/core/notes.txt": "Core engine architecture notes and details.",
    "src/core/architecture.png": "RAW_IMAGE_BYTES", # SHOULD BE SKIPPED

    # --- Level 4: src/core/cuda/ ---
    "src/core/cuda/kernel.cu": "__global__ void matmul_kernel(float* A) { int idx = threadIdx.x; }",
    "src/core/cuda/kernel.cuh": "#ifndef KERNEL_CUH\n#define KERNEL_CUH\n#endif",
    "src/core/cuda/data.zip": "ZIP_ARCHIVE_BYTES",    # SHOULD BE SKIPPED

    # --- Level 5: src/core/cuda/ops/ ---
    "src/core/cuda/ops/fused_ops.py": "def fused_add_rms_norm():\n    pass",
    "src/core/cuda/ops/settings.yml": "precision: fp16\noptimization_level: 3"
}


def setup_test_environment(source_dir: str):
    dirpath = Path(os.getcwd()) / source_dir
    if os.path.exists(dirpath):
        shutil.rmtree(dirpath)
        print(f"Cleaned existing '{dirpath}' directory.")

    valid_count = 0
    skipped_count = 0

    for path, content in FILES_TO_CREATE.items():
        # Ensure parent directory exists
        fpath = dirpath / path
        os.makedirs(os.path.dirname(fpath), exist_ok=True)
        # Write file contents
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(content)
        ext = os.path.splitext(path)[1].lower()
        if ext in {".md", ".toml", ".py", ".sh", ".txt", ".cu", ".cuh", ".yml"}:
            valid_count += 1
        else:
            skipped_count += 1

    print(f"✅ Generated '{dirpath}' successfully!")
    print(f"  └ Total Files Created: {len(FILES_TO_CREATE)}")
    print(f"  └ Valid Target Files: {valid_count}")
    print(f"  └ Intentionally Skipped Files: {skipped_count}\n")
# def setup_test_environment(source_dir: str):
#     """Sets up a mock project space with nested documents to verify search paths."""
#     if os.path.exists(source_dir):
#         shutil.rmtree(source_dir)
#     os.makedirs(source_dir, exist_ok=True)
#     # Root source target
#     with open(os.path.join(source_dir, "readme.md"), "w", encoding="utf-8") as f:
#         f.write("# Sandbox Project\nVerifying our pipeline integration across discrete files.")
#     # Nested script layer
#     nested_dir = os.path.join(source_dir, "src", "core")
#     os.makedirs(nested_dir, exist_ok=True)
#     with open(os.path.join(nested_dir, "engine.py"), "w", encoding="utf-8") as f:
#         f.write("def run_inference():\n    return 'RAG result pipeline output'")
