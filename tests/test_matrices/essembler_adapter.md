#  essembler adapter

## Test Matrix

| Behavior | Unit test? | How |
|---|---|---|
| Adapter can be constructed with retrievers | YES | Instantiate with fake retrievers and verify construction succeeds |
| Adapter creates the domain `EnsembleRetrievalOptimizer` | YES | Mock/replace the optimizer and verify constructor arguments |
| Retrievers are passed to the optimizer unchanged | YES | Inspect the optimizer constructor arguments |
| Weights are passed to the optimizer unchanged | YES | Construct with explicit weights and verify configuration |
| `rrf_k` is passed to the optimizer unchanged | YES | Construct with explicit `rrf_k` and verify configuration |
| `retrieve()` delegates the query unchanged | YES | Fake optimizer records the received query |
| `retrieve()` delegates `top_k` unchanged | YES | Fake optimizer records the received `top_k` |
| `retrieve()` returns the optimizer's results unchanged | YES | Fake optimizer returns deterministic `QueryResult` objects |
| Known `IndexerError` propagates unchanged | YES | Fake optimizer raises `IndexerError`; assert the same error reaches the caller |
| Unexpected optimizer exception is translated to `EnsembleRetrievalError` | YES | Fake optimizer raises `RuntimeError`; assert `EnsembleRetrievalError` |
| Original unexpected exception is preserved as `__cause__` | YES | Inspect `exc_info.value.__cause__` |
| Ensemble error identifies the query | YES | Assert the query appears in the exception message |
| Ensemble error contains retrieval context | YES | Inspect exception context for stage, operation, source, retriever count, and `top_k` |
| Correct retriever count is included in error context | YES | Use a known number of fake retrievers and inspect `context["data"]["retriever_count"]` |
| Correct `top_k` is included in error context | YES | Trigger failure and inspect `context["data"]["top_k"]` |
| Actual RRF/ensemble fusion algorithm works | NO — adapter unit test | Responsibility of `EnsembleRetrievalOptimizer` domain-service tests |
| Retriever ranking/weighting logic works | NO — adapter unit test | Responsibility of `EnsembleRetrievalOptimizer` tests |
| Individual BM25/Chroma retrievers work | NO | Tested by their respective adapter suites |
| Real retrieval infrastructure is contacted | NO — unit test | Integration/component test |
| Retrieval quality is correct | NO — unit test | Evaluation/integration concern |
