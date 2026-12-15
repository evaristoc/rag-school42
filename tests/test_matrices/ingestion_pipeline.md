# ingestion_pipeline

## Test Matrix (to be completed)

| Behavior | Unit test? | Current status / How |
|---|---|---|
| Runner accepts input/output directories | YES | Passed into `execute()` |
| Runner assembles the pipeline | YES — indirectly | `PipelineAssembler.assemble()` called by `execute()` |
| Runner executes ingestion | YES — indirectly | `manager.run_ingestion()` |
| Runner performs disk-output verification | YES — indirectly | `verify_disk_outputs()` called after ingestion |
| Input directory is validated | YES | `DocumentLoader` raises `DocumentSourceNotFoundError` |
| Input directory must contain valid documents | YES | `DocumentLoader` raises `EmptyCorpusError` |
| Unsupported files are ignored | YES | `DocumentLoader` filters by `FExtension` |
| Document read failures are translated | YES | `DocumentReadError` |
| Empty corpus is translated | YES | `EmptyCorpusError` |
| BM25 indexing failures are translated | YES | `LexicalStoreIndexingError` |
| BM25 save failures are translated | YES | `LexicalStoreSaveError` |
| BM25 load failures are translated | YES | `LexicalStoreLoadError` |
| BM25 query failures are translated | YES | `LexicalStoreQueryError` |
| Chroma indexing failures are translated | YES | `VectorStoreIndexingError` |
| Chroma query failures are translated | YES | `VectorStoreQueryError` |
| Chroma configuration failures are translated | YES | `VectorStoreConfigurationError` |
| LLM connection failures are translated | YES | `LLMEngineConnectionError` |
| LLM middleware/framework failures are translated | YES | `LanguageModelMiddlewareError` |
| Invalid/empty LLM response is rejected | YES | `LanguageModelResponseError` |
| Runner catches unexpected exceptions | YES — indirectly | Creates `AppUnhandledException` |
| Runner delegates fatal handling to `ErrorHandler` | YES — indirectly | `ErrorHandler.handle(..., fatal=True, ...)` |
| Resource cleanup occurs after execution | YES — indirectly | `manager.close_indexers()` and cleanup |
| Sandbox selection is captured by CLI | YES | `use_sandbox` is part of `ValidIngestionCLIConfig` |
| CLI creates the sandbox | NO | Responsibility was removed from CLI |
| Runner knows whether sandbox mode is requested | YES | `use_sandbox` reaches `execute()` |
| Runner validates the input directory regardless of sandbox mode | YES | Loader performs source validation |
| Disk output directory must exist | PARTIAL | `verify_disk_outputs()` currently asserts it |
| BM25 output must contain files | YES | Existing `verify_disk_outputs()` assertion |
| Chroma output directory must exist | YES | Existing `verify_disk_outputs()` assertion |

## After policy implementation

| Planned behavior | Status | Intended policy |
|---|---|---|
| Define the definitive sandbox lifecycle | PLANNED | Clearly establish who creates, uses, and removes the sandbox |
| Sandbox environment configuration under `src/config` | PLANNED | Move environment-manipulation helpers out of `tests` |
| Runner creates/configures sandbox when requested | PLANNED | Sandbox becomes a runner/application concern rather than CLI behavior |
| Validate sandbox input directory after setup | PLANNED | Runner verifies that the effective `in_dir` actually exists |
| Define failure policy for missing sandbox input | PLANNED | Explicit application error rather than accidental downstream failure |
| Define failure policy for empty sandbox input | PLANNED | Explicit application error rather than accidental downstream failure |
| Missing output directory policy | PLANNED | Decide whether this is fatal and which error represents it |
| Empty output directory policy | PLANNED | Decide whether this is fatal and which error represents it |
| Output verification error context | PLANNED | Add appropriate `ErrorContext` for verification failures |
| Cleanup failure policy | PLANNED | Decide whether cleanup failures are fatal, warnings, or secondary errors |
| Missing cleanup path policy | PLANNED | Decide whether absence is normal or anomalous |
| Indexer resource-close failure policy | PLANNED | Decide whether teardown failure can override a primary failure |
| Consistent fatal/non-fatal propagation policy | PLANNED | Centralize final decision-making in `ErrorHandler` |
| Runner-specific error enrichment | PLANNED | Add runner execution context where useful |
| Complete integration test with controlled ingestion input | PLANNED | Test real runner orchestration using a known valid corpus |
| Complete disk-output verification | PLANNED | Verify all required artifacts, including Chroma contents if required |

