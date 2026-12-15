VENV = .venv
SRC = src
LLM = llm
VLLM = vllm-0.10.1
LLMZIP = $(VLLM).zip
LLMDIST = $(LLM)/dist
DATASETSZIP = datasets_public.zip
MOULINETTEZIP = moulinette.zip
ROOTPATH := $(abspath $(CURDIR))
MODELFILE = $(SRC)/config/Modelfile
MODEL_NAME = qwen3:0.6b-RAGCODAM

# Detect OS
OS := $(shell uname -s 2> /dev/null || echo Windows)

# Check OS and assign path variables safely
ifeq ($(OS),Linux)
    VIRT := $(VENV)/bin
else ifeq ($(OS),Windows)
    VIRT := $(VENV)/Scripts
else
    $(error ERROR: detected a non-supported OS ($(OS)). Build terminated.)
endif

.PHONY: install lint test clean run debug

# Install dependencies with uv, create venv, and unpack raw data
install:
	@if ! command -v uv > /dev/null 2>&1; then \
		echo "ERROR: 'uv' was not found. Please verify that uv is installed and accessible from global path. Exiting."; \
		exit 1; \
	fi
	@# Controleer of unzip is geïnstalleerd
	@if ! command -v unzip > /dev/null 2>&1; then \
		echo "ERROR: 'unzip' was not found. Please verify that unzip package manager is correctly installed and accessible from global path. Exiting."; \
		exit 1; \
	fi
	@if [ ! -d ".venv" ]; then \
		uv venv; \
	else \
		echo "A .venv already exists."; \
	fi
	uv sync --all-groups
	mkdir -p data/raw
	mkdir -p data/datasets
	@if ls $(LLMZIP) 1> /dev/null 2>&1; then \
		unzip -o $(LLMZIP) -d data/raw; \
	else \
		echo "No zip file found in vllm documentation to unpack."; \
		exit 1; \
	fi
	@if ls $(DATASETSZIP) 1> /dev/null 2>&1; then \
		unzip -o $(DATASETSZIP) -d data/datasets/; \
		mv data/datasets/datasets_public/public/* data/datasets/ 2>/dev/null || true; \
		rmdir data/datasets/datasets_public/public 2>/dev/null || true; \
	else \
		echo "No zip file found for public datasets to unpack."; \
	fi
	@if ls $(MOULINETTEZIP) 1> /dev/null 2>&1; then \
		unzip -o $(MOULINETTEZIP) -d .; \
	else \
		echo "No zip file found for moulinettes to unpack."; \
	fi
	@echo "Starting Ollama background service..."
	@ollama serve > /dev/null 2>&1 & \
	echo "... Waiting for Ollama to respond..."; \
	until ollama list > /dev/null 2>&1; do sleep 1; done
	@if echo "/exit" | ollama run $(MODEL_NAME) 1> /dev/null 2>&1; then \
		echo "'$(MODEL_NAME)' was correctly controlled."; \
	else \
		echo "'$(MODEL_NAME)' was not found - creating it."; \
		ollama create $(MODEL_NAME) -f $(MODELFILE); \
		pkill ollama 1> /dev/null 2>&1; \
		echo "'$(MODEL_NAME)' successfully created."; \
	fi

# Run code quality checks strictly over src using uv
lint:
	uv run flake8 src
	uv run mypy --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs src

# Run test suite
test:
	uv run pytest

# Clean up data and build artifacts
clean:
	rm -rf data
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +

# Run the main application module
run:
	uv run python -m index

# Run the application interactively with Python's built-in debugger (pdb)
debug:
	uv run python -m pdb -m index