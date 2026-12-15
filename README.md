_This project has been created as part of the 42 curriculum by ecarabal_

# RAG Against the Machine

A Retrieval-Augmented Generation system exploring specialized lexical retrieval, hybrid ranking and local LLM integration.

The project primarily investigates lexical retrieval and retrieval pipeline design over a mixed technical corpus. Generation is implemented as an additional stage to demonstrate local LLM integration, rather than as the primary subject of retrieval evaluation.

## Overview

RAG Against the Machine is a Retrieval-Augmented Generation project developed as part of the 42 curriculum.

Using the [vLLM](https://github.com/vllm-project/vllm) GitHub repository as its knowledge base, the project explores document processing and retrieval across two distinct domains: Python source code and Markdown documentation.

Its retrieval architecture relies on three independently configured BM25 indexers:

- **docs:** specialized for documentation retrieval.
- **codepy:** specialized for Python source code retrieval.
- **all:** combines both domains into a unified lexical retrieval strategy.

Their results can be combined through configurable weighted Reciprocal Rank Fusion (RRF), with an optional cross-encoder reranking stage.

Retrieved information is subsequently used to augment prompts sent to a locally hosted language model through DSPy and Ollama.

Beyond the RAG implementation itself, the project explores architectural design, configuration management, error handling and automated testing.

## Engineering principles

### Architectural exploration: Hexagonal Architecture

The project explores Hexagonal Architecture, applying its principles of separation of concerns and dependency inversion where they provide practical value.

Design patterns such as Factory and Strategy support modularity and interchangeable implementations.

Abstractions are introduced where they offer meaningful decoupling, flexibility or testability, rather than being pursued as an end in themselves.

Inspired on hexagonal architecture the code was divided into 4 main dimensions:

- Domain: Business rules, domain contracts and application-independent interfaces.
- Ports: Interfaces and base classes defining the boundaries through which the domain interacts with external components. In this project, ports are organized within the domain directory.
- Adapters: Concrete implementations connecting these interfaces to external technologies. They are organized within infrastructure.
- Application: Use cases and orchestration coordinating the domain and infrastructure components.

An additional errors dimension was introduced to centralize error types, contextual information and error handling policies.

### Heavy use of OOP

I deliberately avoided using Python's native data types in favour of custom object-oriented classes and conventional OO design patterns. Although this makes the code somewhat more complex, it also provides an opportunity to understand and practise object-oriented programming concepts that are common to other languages, such as Java, C++ and TypeScript, thereby making it easier to transition to them in the future, if needed.

### Architectural consistency and extensibility

New implementations follow the same established architectural patterns across the application.

Factories, strategies, interfaces and application integration points maintain consistent structures, making the system easier to extend and maintain.

Additional retrieval approaches can be integrated through the same organization, although each requires its own implementation.

Vector retrieval was also explored during development, but the project ultimately focused on developing and evaluating its lexical retrieval strategies.

### Configuration management

Application configuration is managed through environment variables and assembled into a hierarchy of Pydantic models.

A composed configuration contract validates and organizes settings for document processing, indexing, retrieval, generation and dataset management.

Validation rules enforce parameter constraints and business invariants before configurations reach downstream components.

### Error handling

Error handling is treated as an explicit design concern, with dedicated error types, contextual information and centralized handling mechanisms.

### Testing

Unit testing was introduced early in development to validate individual components and support iterative implementation.

### Bonus: Local HTTP API

A server querying the index and answering questions over a small local HTTP API, so the system can be driven by something other than the CLI.

### Project Folder Structure overview

<pre>
📄 server.py
│
📁 src
│
├── 📄.env.development                             contains all configurable params (gitignored)
├── __init__.py
├── 📄__main__.py
│
<details>
<summary>📁 config  GENERAL CONFIGURATION FOLDER</summary>
│   ├── 📄Modelfile                                gwen3:0.6 reconfiguration (gitignored)
│   ├── 📄Modelfile.example
│   ├── __init__.py
│   ├── 📄config_env.py                            loads the .env
│   ├── 📄console.py                               centralized Rich console instance
│   └── 📄setup.py                                 loads environment configuration and initializes application logging
</details>
│
<details>
<summary>📁 domain  DOMAIN FOLDER</summary>
│   │
│   ├── 📁 contracts                                DATA CARRIERS AND VALIDATORS
│   │   ├── 📁 dtos
│   │   │   ├── __init__.py
│   │   │   ├── 📄raw_document_dto.py               raw document container
│   │   │   ├── 📄valid_chunk_dto.py                transition from raw to chunk
│   │   │   ├── 📄index_payload_dto.py              transition from chunk to indexers
|   |   |   ├── 📄query_result_dto.py               used between retrievals, child of minimal source
|   |   |   ├── 📄minimal_source_dto.py             pydantic minimal source
|   |   |   ├── 📄dataset_inputs_dtos.py            pydantic dataset inputs
|   |   |   └── 📄dataset_results_dtos.py           pydantic dataset outputs
|   |   |
│   │   └── 📁 validation
│   │       ├── __init__.py
│   │       └── 📄valid_inputfolder.py              advanced composite validator and param carrier
│   │
│   ├── 📁 ports                                    INTERFACES AND BASE CLASSES
│   │   ├── 📁 clients
|   |   |   ├── __init__.py
|   |   |   └── healthchecker_interface.py          interface for client to Ollama server
|   |   |
│   │   ├── 📁 ingestors
|   |   |   ├── __init__.py
|   |   |   ├── 📄chunker_interface.py              interface for chunker
|   |   |   ├── 📄lexicaltokenizer_interface.py     interface for lexical tokenizer functionalities
|   |   |   ├── 📄doc_loader_interface.py           interface for corpus loader
|   |   |   └── 📄doc_processor_interface.py        interface for document processing
|   |   |
│   │   ├── 📁 retrievers
|   |   |   ├── __init__.py
|   |   |   └── 📄retrievers.py                     interface for retriever
|   |   |
│   │   └── 📁 generators
|   |       ├── __init__.py
|   |       └── 📄generator_interface.py            interface for generator (dspy)
│   │
│   └── 📄indexer_interface.py                      interface for indexers
</details>
│
<details>
<summary>📁 errors  ERRORS FOLDER</summary>
│   ├── __init__.py
│   ├── 📄base_errors.py                            base classes for domain-specific errors
│   ├── 📄context_decorator.py                      decorates methods to add error context at catching
│   ├── 📄domain_errors.py                          hierarchy of concrete classes of domain-specific errors
│   └── 📄error_handler.py                          error handler
</details>
│
<details>
<summary>📁 infrastructure  INFRASTRUCTURE FOLDER</summary>
│   └── 📁 pipeline
|       ├── __init__.py
│       ├── 📄pipelinemanager.py                     coordinates construction / configuration of components
│       ├── 📄indexer_factory.py                     indexer factory
|       ├── 📄indexer_lexical.py                     concrete class of (sparse) indexer and retriever
│       ├── 📁 ingestors
|       |   ├── __init__.py
|       |   ├── 📁 chunking_strategies
|       |   |   ├── __init__.py
|       |   |   ├── 📄agnosticchunker_dispatcher.py  chunk strategies dispatcher
|       |   |   ├── 📄langchunking_strategies.py     langchain chunk strategies
|       |   |   ├── 📄customchunking_strategies.py   custom chunk strategies (NOTE: not accessible without changing a line in the code)   
|       |   |   └── 📄tokenizer_interface.py         tokenizer hack (unused)
|       |   ├── 📁 tokenizers
|       |   |   ├── __init__.py
|       |   |   ├── 📄all_tokenizer.py               combines code and docs tokenizer
|       |   |   ├── 📄code_tokenizer.py              tokenizer specific for python code
|       |   |   └── 📄docs_tokenizer.py              tokenizer specific for documents in general
|       |   ├── 📄doc_loader_adapter.py              loads the corpus
|       |   └── 📄doc_processor_adapter.py           runs the doc_loader and applies the chunk strategies
|       |
│       ├── 📁 retrievers
|       |   ├── __init__.py
|       |   ├── 📄ensemble_retriever_adapter.py      implements the retrieval pipeline
|       |   ├── 📄indexer_retrieve_service.py        in charge of retrieving from all the indexers
|       |   ├── 📄rrfusion_service.py                rrf service to fuse hybrid scores from indexers
|       |   └── 📄crossencoder_service.py            service for query-document relevance scoring and reranking
|       |
│       ├── 📁 clients
|       |   ├── __init__.py
|       |   └── 📄ollama_healthchecker.py
|       |
│       └── 📁 generators
|           ├── __init__.py
|           ├── 📄dspy_llm_gateway.py                dspy gateway connection to Ollama; Signature
|           └── 📄dspy_generator_adapter.py          dspy generator (from generator interface, uses gateway)
|
</details>
│
<details>
<summary>📁 application  APPLICATION FOLDER</summary>
    ├── 📄__init__.py
    ├── 📄cli.py                                    search, answer, search_*/answer_dataset, evaluate
    ├── 📄data_processor.py                         centralized I/O handling
    ├── 📄assembler.py                              setups pipeline manager, indexers and runners
    ├── 📄pipeline_runner.py                        base class for all runners
    ├── 📄ingestion_pipeline_runner.py              runs ingestion pipeline
    ├── 📄search_pipeline_runner.py                 runs retrieval pipeline
    └── 📄answer_pipeline_runner.py                 runs generation pipeline
</details>

</pre>

## Technical highlights

- Three specialized and independently configured BM25 indexers, allowing mixing retrieval and as well as specific tests.
- Domain-specific tokenization and chunking.
- Configurable BM25 parameters (`k1` and `b`).
- Weighted Reciprocal Rank Fusion across retrieval strategies.
- Optional cross-encoder reranking.
- Local LLM integration through DSPy and Ollama.
- Model behavior configuration through an Ollama Modelfile.
- Environment-based configuration with Pydantic validation.
- Consistent Factory and Strategy patterns.

## RAG pipeline

The system follows the main stages of a Retrieval-Augmented Generation pipeline:

1. **Ingestion:** Documents are loaded from the knowledge base.
2. **Chunking:** Documents are divided into retrieval units using domain-specific processing strategies.
3. **Indexing:** Multi-index lexical retrieval with domain-specific and unified retrieval strategies using three independently configured BM25 indexes are built. This setup is not new and have been previously investigated years before the AI era (eg. [A Study on Ranking Fusion Approaches for the Retrieval of Medical Publications](https://www.mdpi.com/2078-2489/11/2/103)) or even persented on well known tool documentation (eg. [Reciprocal rank fusion](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)).
4. **Retrieval:** combined lexical retrieval treated with reciprocal rank fusion and optional crossencoding.
5. **Generation:** Retrieved context is provided to the local language model to generate an answer.

### Ingestion

#### Chunking and tokenization

The ingestion pipeline applies domain-specific chunking strategies to accommodate the structural differences between Markdown documentation and Python source code.

Chunking is implemented through **LangChain's recursive character-based splitting capabilities** using language-specific separators to preserve meaningful document boundaries. The LangChain splitters where also configured not to exceed a max chunk size.

> NOTE: There is an optional script with custom chunking on the same folder that can not be accessed without a small change in the code, and that was used for comparative analysis

The choice of the recursive character-based splitting was precisely selected due to the imposition of an configurable max chunk size as hard interface contract, with a limit of 2000, but there were no clear clues of if that referred to _tokens_ or _characters_, the only clue being the suggested boundaries we should consider (`start_character_index` and `end_character_index`). So in this project, chunk size was assumed as **based on number of characters**. Because of that, the most suitable splitting techinque was found to be the recursive character-based one.

Differently to the recursive splitter, the native markdown splitter don't split by length of content but by markdown hierarchy, having chunks that would have exceeded the max chunk size as a result.

Chunking requires balancing two objectives: preserving the semantic structure of the original content and enforcing a maximum chunk size.

For structured technical documentation, using document boundaries such as Markdown headings provides a useful starting point. However, document structure alone cannot guarantee that individual chunks remain within the required size limits. Oversized sections therefore require an additional splitting mechanism, such as a sliding window.

My initial implementation focused on character-based segmentation and source-position tracking. During development, I explored different approaches to reconcile maximum chunk size, overlap and accurate character offsets.

#### Indexing

##### Specialized BM25 indexers

The project implements three independently configured BM25 indexes, each operating on a different representation of the knowledge base.

Each indexer has independent configuration parameters, including:

- Tokenization strategy.
- Chunk size and overlap.
- BM25 term saturation (`k1`).
- BM25 document length normalization (`b`).

| Indexer | Domain | Chunk Splitter | Tokenizer | Purpose |
| --- | --- | --- | --- | --- |
| docs | Markdown documentation | recursive with markdown as language | Enabled | Documentation retrieval |
| codepy | Python source code | recursive with python as language | Disabled | Code retrieval |
| all | Combined | domain-dependent recursive splitting | Enabled | Unified retrieval |

#### Workflow

```
RAG AGAINST THE MACHINE
                 Retrieval-Augmented Generation Pipeline
============================================================================

  STAGE 1: INGESTION
  ==================

                 +---------------------------+
                 |       Knowledge Base      |
                 |        vLLM Repository    |
                 +-------------+-------------+
                               |
                               v
                 +---------------------------+
                 |       Document Loader     |
                 |   Markdown / Python files |
                 +-------------+-------------+
                               |
                               v
                 +---------------------------+
                 |      Document Processor   |
                 |   Domain-specific Chunking|
                 +-------------+-------------+
                               |
                               v
                 +---------------------------+
                 |      Processed Chunks     |
                 |   Text + Source Metadata  |
                 +-------------+-------------+
                               |
                               v
                 +---------------------------+
                 |       Indexer Factory     |
                 +-------------+-------------+
                               |
                  +------------+------------+
                  |            |            |
                  v            v            v
             +---------+  +---------+  +---------+
             |  docs   |  | codepy  |  |   all   |
             |  BM25   |  |  BM25   |  |  BM25   |
             +----+----+  +----+----+  +----+----+
                  |            |            |
                  v            v            v
             +---------+  +---------+  +---------+
             | Markdown|  | Python  |  |Combined |
             |  Index  |  |  Index  |  |  Index  |
             +---------+  +---------+  +---------+
```

### Retrieval

#### Retrieval Architecture

##### indexers

Each indexer is independently consulted passing them the same queries in batches of queries. The result is an array scores of dim: `num_indexers x num_queries x num_retrieved_docs`. Each query is matched by its lists of scores by index.

##### weighted reciprocal rank fusion

The array is looped and transformed so the WRRF treats each query / lists of scores iteratively. The implemented WRRF is based on the standard formulation by Cormak at al. ([Reciprocal rank fusion outperforms condorcet and individual rank learning methods](https://dl.acm.org/doi/10.1145/1571941.1572114))

The implementation supports configurable weights for the individual indexers, allowing their relative contributions to be adjusted.

#### second-stage retrieval: crossencoder reranking (optional)

A cross encoder using a `ms-marco-MiniLM-L-6-v2` embedder is then implemented on the results of WRRF.

The cross-encoder evaluates query-document relevance to refine the ordering of retrieved candidates.

The crossencoding was made optional by selecting an option on the configuration before the retrieval starts.

#### Workflow

```
RAG AGAINST THE MACHINE
                 Retrieval-Augmented Generation Pipeline
============================================================================

   STAGE 2: RETRIEVAL
  ==================

             +---------------------------+
             |       User Query          |
             +-------------+-------------+
                           |
                           v
             +---------------------------+
             |   Index Retrieval Service |
             +-------------+-------------+
                           |
              +------------+------------+
              |            |            |
              v            v            v
         +---------+  +---------+  +---------+
         |  docs   |  | codepy  |  |   all   |
         | Search  |  | Search  |  | Search  |
         +----+----+  +----+----+  +----+----+
              |            |            |
              v            v            v
         +---------+  +---------+  +---------+
         | Ranked  |  | Ranked  |  | Ranked  |
         | Results |  | Results |  | Results |
         +----+----+  +----+----+  +----+----+
              |            |            |
              +------------+------------+
                           |
                           v
            +---------------------------+
             |  Weighted Reciprocal      |
             |      Rank Fusion          |
             +-------------+-------------+
                           |
                           v
             +---------------------------+
             |     Fused Ranked Results  |
             +-------------+-------------+
                           |
                           v
                  +----------------+
                  | Cross-Encoder  |
                  |   Enabled?     |
                  +-------+--------+
                          |
                 +--------+--------+
                 |                 |
               YES                 NO
                 |                 |
                 v                 |
        +----------------+         |
        | Cross-Encoder  |         |
        |   Reranking    |         |
        +-------+--------+         |
                 |                 |
                 v                 |
        +----------------+         |
        | Reranked       |         |
        | Results        |         |
        +-------+--------+         |
                 |                 |
                 +--------+--------+
                          |
                          v
             +---------------------------+
             |     Final Ranked Chunks   |
             +---------------------------+
```

### Generation

The generation component uses:

- **DSPy:** LLM interaction and orchestration.
- **Ollama:** Local model inference.
- **Modelfile:** Model configuration and response behavior.

The model is configured to fit RAG settings so it behaves as grounded answer assistant through Modelfile. To achieve that, I configured the model parameters so the thinking  disabled, and the temperature to a minimum. Also the repeat penalty was increased to prevent repetitive wording. Number of top tokens and probabilities where not severely modified. Additionally, context window and was small and the maximum number of tokens allowed per response were set to small values to increase efficiency.

The implementation was a lazy initialization combined with instance-level caching by reusing the same predictor. The predictor lives as long as the adapter instance.

Similarly, the Ollama server is only started when the generation begins, and last open until the generation is finished, after which the server is nicely closed.

```
# terminal snapshot of health check and initialization of Ollama server and model check
 Starting Ollama                                                                                                 
 Checking Ollama Server Health
 Checking Ollama Server Health
 Checking Ollama Server Health
models - expected: openai/qwen3:0.6b-RAGCODAM, installed: ['qwen3:0.6b-RAGCODAM', 'qwen3:0.6b', 
'qwen2.5-coder:0.5b', 'llama3.2:latest']
 Starting Ollama                                                                                                 
 Checking Ollama Server Health
 Checking Ollama Server Health
 Checking Ollama Server Health
models - expected: openai/qwen3:0.6b-RAGCODAM, installed: ['qwen3:0.6b-RAGCODAM', 'qwen3:0.6b', 
'qwen2.5-coder:0.5b', 'llama3.2:latest']

... # answer for a query

```

#### Workflow

```
RAG AGAINST THE MACHINE
                 Retrieval-Augmented Generation Pipeline
  STAGE 3: GENERATION
  ===================

             +---------------------------+
             |       User Query          |
             +-------------+-------------+
                           |
                           |
             +-------------+-------------+
             |                           |
             v                           v
    +-------------------+     +----------------------+
    | Final Retrieved  |     |     DSPy Generator    |
    | Context / Chunks |---->|                      |
    +-------------------+     |   Query + Context    |
                              +----------+-----------+
                                         |
                                         v
                              +----------------------+
                              |     Ollama Gateway   |
                              +----------+-----------+
                                         |
                                         v
                              +----------------------+
                              |    Local LLM Model   |
                              |       Qwen3           |
                              +----------+-----------+
                                         |
                                         v
                              +----------------------+
                              |   Generated Answer   |
                              +----------------------+
```

## Design decisions

There are several reasons for the design decisions made for this implementation. To mention some:

- multi-domain indexing: the fact that queries could be of at least two different types suggested that they belonged to different domains that should be treated differently
- flexibility: the project was made with flexibility in mind; although the configuration to toggle between indexers was not included, the code still allows to either use a single indexer or recombine them by just commenting a few lines in the assembler
- all lexical because:
  - simplicity: lexical implementation showed to be simple to setup
  - easy extensible: keeping a single type of indexer facilitated the implementation of simple factory rules
  - fast: lexical indexing was fast to run than its vectorial counterpart
  - nature of the documentation source: technical documentation can be particularly suitable for lexical retrieval, or at least being sufficient compared to dense indexation (eg. [Deep Is Better? An Empirical Comparison of Information Retrieval and Deep Learning Approaches to Code Summarization](https://dl.acm.org/doi/10.1145/3631975)), more specially when queries contain exact terminology, identifiers, API names, configuration parameters or code symbols. For those cases, lexical indexers like BM25 offers advantages such as:
    - Exact terminology: It rewards matching query terms with document terms.
    - Rare identifiers: Unusual technical terms can carry substantial discriminative value through inverse document frequency.
    - Configuration names: Exact parameter names and API symbols can be particularly useful retrieval signals.
    - Interpretability: You can inspect which terms contributed to a document's ranking.
    - No embedding dependency: Index construction doesn't require an embedding model or vector infrastructure.
- lazy initialization of a decoupled predictor during generation phase: the predictor is created only when there is an actual request, keeping the application startup lighter. This mechanism also support operations that don't require an LLM and that are more extensible.
- focus on separation of concerns: this was a general design choice for this project and can be evident at many sections of the code

## Limitations

- Lexical retrieval: BM25 relies on vocabulary overlap and may struggle with semantically related queries that use terminology different from the source documents.
- Chunking: Character-based size constraints do not guarantee semantic coherence. Structural preservation and chunk boundaries remain areas for further experimentation.
- Index architecture: Maintaining three independently configured indexes introduces additional ingestion, storage and retrieval complexity.
- Generation: The relatively small local model limits the complexity and reliability of generated answers.
- Evaluation: Retrieval metrics measure document relevance, not the factual correctness or completeness of generated answers.

## Evaluation

For default values of the following list of parameters (values not shown):

- maximum chunk size and overlap
- BM25 saturation (k1) and text normalization (b)
- weights for the wrrf
- k_times (multiply k during retrieval to increase the pool of retrieved documents)
- enabled / disabled tokenization

here the recalls for the public datasets:

Recall@k for code (no crossencoder):

```
Recall@k=1: 0.300
Recall@k=3: 0.480
Recall@k=5: 0.560
Recall@k=10: 0.650
```

Recall@k for docs (no crossencoder):

```
Recall@k=1: 0.630
Recall@k=3: 0.750
Recall@k=5: 0.800
Recall@k=10: 0.860
```

## Installation and configuration

The application uses a `.env` file for environment-based configuration. A `.env.example` template should be provided to document the available settings.

The vLLM repository is used as the source knowledge base.

```
# Install (uv is mandatory, the files required for installation are required; the install will also check the presence of the required model in Ollama)
make install
source .venv/bin/activate

# Index (BM25 only, fast)
uv run python -m src index # for a default, pre-configurated ingestion
uv run python -m src index --max_chunk_size 2000

# Search a single query
uv run python -m src search "How to configure OpenAI server?" # for a default search
uv run python -m src search "How to configure OpenAI server?" --k 10

# Generate answer for a single query
uv run python -m src answer "How to configure OpenAI server?" # for a default answer
uv run python -m src answer "How to configure OpenAI server?" --k 10

# batch search
uv run python -m src search_dataset # for a default search on code dataset
uv run python -m src search_dataset \
    --dataset_path data/datasets/UnansweredQuestions/dataset_docs_public.json \
    --k 10 \
    --save_directory data/output/search_results

# batch answers (require to run batch search first)
uv run python -m src search_dataset # for a default answer on code dataset
uv run python -m src answer_dataset \
    --student_search_results_path data/output/search_results/dataset_docs_public.json \
    --save_directory data/output/search_results_and_answer

# evaluate (recall@k)
uv run python -m src evaluate # for a default evaluate on code dataset
uv run python -m src evaluate \
    --student_results_path data/output/search_results/dataset_docs_public.json \
    --dataset_path data/datasets/AnsweredQuestions/dataset_docs_public.json
```

## Usage

```uv run python -m src answer "How does vLLM serve OpenAI-compatible APIs?" --k 5```

It will get the following answer:

```
vLLM serves OpenAI-compatible APIs by starting the server via the CLI command: `vllm serve <model>`, which uses the OpenAI-compatible protocol to enable model inference. The API server communicates over a secure protocol and supports various parameters like rerank pooling for efficiency. It also integrates with the `llm_engine` class for asynchronous processing and leverages the provided API definitions from the documentation.
```

## Challenges and lessons learned

- understanding and exploring non-functional attributes like notions of hexagonal architecture and domain specific error policy were all personal quests from which I feel I benefited the most, even if that meant a bigger effort and dedication to this project than the average student. No regrets here.

## Possible improvements

- after exploring the effect of the architectural choices, particularly the use of domain-based indexes and one bridge, I would consider to move my focus on a better document pre-treatment and chunking strategy instead. I would like to compare my approach with other approaches that followed a different path and evaluate its application and cost-effectiveness in a commercial setting. **DONE ✔️**
