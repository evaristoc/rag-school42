# Chroma_Adapter — Test Documentation

## Test-design overview

The test suite for `Chroma_Adapter` is already quite comprehensive.

It covers:

- construction and initial state
- lazy initialization
- indexing
- empty inputs
- data translation into Chroma
- search
- result normalization
- persistence
- lifecycle management
- unsupported configuration
- infrastructure errors
- multiple adapter instances

The tests use a combination of:

- `pytest` fixtures
- `monkeypatch`
- lightweight fake objects/classes
- parametrization
- temporary filesystem storage through `tmp_path`

The main testing principle is:

> Test the adapter's behavior and its interaction with Chroma, while avoiding
> unnecessary dependency on real Ollama or other external services.

---

# Test matrix

### RECENT UPDATE

| Behavior | Unit test? | How |
|---|---|---|
| Adapter exposes `"chroma"` as engine tag | YES | Direct assertion |
| Adapter starts without initialized Chroma client | YES | Assert `_engine` and `_embedding` are `None` |
| Indexing an empty corpus does nothing | YES | Call `index([])` and verify state remains unchanged |
| Indexing lazily initializes Chroma | YES | Mock `PersistentClient` and embedding function with `monkeypatch` |
| Chroma client receives correct configuration | YES | Fake `PersistentClient` captures the configured path |
| Embedding function receives correct configuration | YES | Fake `OllamaEmbeddingFunction` captures its arguments |
| Indexed chunk IDs are passed unchanged | YES | Capture arguments passed to `collection.add()` |
| Indexed text content is passed unchanged | YES | Capture `documents` passed to `collection.add()` |
| Indexed metadata is passed unchanged | YES | Capture `metadatas` passed to `collection.add()` |
| Multiple chunks are indexed together | YES | Capture one `collection.add()` call and verify all entries |
| Search normalizes Chroma's nested result structure | YES | Provide deterministic fake Chroma response |
| Search passes query unchanged | YES | Capture `query_texts` |
| Search respects `top_n` | YES | Capture `n_results` |
| Search before initialization returns empty list | YES | Call `search()` on fresh adapter |
| `_format_results()` converts valid Chroma results correctly | YES | Directly test transformation with deterministic input |
| `_format_results()` handles empty/missing results | YES | Parametrize `{}`, `{"ids": []}`, `{"ids": [[]]}`, and `None` |
| `load()` initializes a fresh adapter | YES | Mock Chroma client and embedding function |
| `close()` releases resources | YES | Fake engine and assert references become `None` |
| `close()` is safe before initialization | YES | Call `close()` on fresh adapter |
| Unsupported LLM provider raises an error | YES | Modify provider and assert exception |
| Collection/indexing failures are wrapped as a typed indexing error | YES — UPDATED | Fake collection raises `RuntimeError`; assert `ChromaStoreIndexingError` |
| Search/query failures are wrapped as a typed query error | YES — UPDATED | Fake collection raises `RuntimeError`; assert `ChromaStoreQueryError` |
| Data persists after adapter instance is closed | YES | Use temporary persistent Chroma directory |
| A second adapter can load persisted data | YES | Close first adapter, create second adapter, then `load()` |
| Full index → close → load → search lifecycle works | YES | Real Chroma persistence with deterministic fake embeddings |
| Real Ollama embeddings are used | NO — unit test | Replaced with deterministic fake embedding |
| Real Ollama service availability | NO — unit test | External-service/integration concern |
| Actual embedding quality | NO — unit test | Model/evaluation concern |
| ChromaDB internals | NO | ChromaDB is a dependency; tests verify adapter interaction |
| Python `tmp_path` behavior | NO | Pytest owns this functionality |
| `EmbeddingFunction` protocol implementation itself | NO | ChromaDB owns the protocol |
| Exact implementation of `_get_collection()` | Indirectly | Tested through `index()`, `search()`, and persistence tests |
| Exact exception type for every possible failure | NO | Only the adapter's defined error boundaries need explicit testing |
| Every possible HTTP/network failure | NO | External-service/integration concern |
| Adapter-level indexing failure is fatal | POLICY — YES | `ChromaStoreIndexingError` propagates to `PipelineManager.build()` |
| Adapter-level query failure is fatal | POLICY — YES | `ChromaStoreQueryError` propagates to `PipelineManager.search_hybrid()` |
| Adapter-level load failure is fatal | POLICY — YES | `ChromaStoreLoadError` propagates to `PipelineManager.warm_up_indexes()` |
| Adapter-level close failure is non-fatal | POLICY — YES | `close()` failure is handled by the shutdown/cleanup layer |


### OLD

| Behavior | Unit test? | How |
|---|---|---|
| Adapter exposes `"chroma"` as engine tag | YES | Direct assertion |
| Adapter starts without initialized Chroma client | YES | Assert `_engine` and `_embedding` are `None` |
| Indexing an empty corpus does nothing | YES | Call `index([])` and verify state remains unchanged |
| Indexing lazily initializes Chroma | YES | Mock `PersistentClient` and embedding function with `monkeypatch` |
| Chroma client receives correct configuration | YES | Fake `PersistentClient` captures the configured path |
| Embedding function receives correct configuration | YES | Fake `OllamaEmbeddingFunction` captures its arguments |
| Indexed chunk IDs are passed unchanged | YES | Capture arguments passed to `collection.add()` |
| Indexed text content is passed unchanged | YES | Capture `documents` passed to `collection.add()` |
| Indexed metadata is passed unchanged | YES | Capture `metadatas` passed to `collection.add()` |
| Multiple chunks are indexed together | YES | Capture one `collection.add()` call and verify all entries |
| Search normalizes Chroma's nested result structure | YES | Provide deterministic fake Chroma response |
| Search passes query unchanged | YES | Capture `query_texts` |
| Search respects `top_n` | YES | Capture `n_results` |
| Search before initialization returns empty list | YES | Call `search()` on fresh adapter |
| `_format_results()` converts valid Chroma results correctly | YES | Directly test transformation with deterministic input |
| `_format_results()` handles empty/missing results | YES | Parametrize `{}`, `{"ids": []}`, `{"ids": [[]]}`, and `None` |
| `load()` initializes a fresh adapter | YES | Mock Chroma client and embedding function |
| `close()` releases resources | YES | Fake engine and assert references become `None` |
| `close()` is safe before initialization | YES | Call `close()` on fresh adapter |
| Unsupported LLM provider raises an error | YES | Modify provider and assert exception |
| Collection/indexing failures are wrapped | YES | Fake collection raises `RuntimeError` |
| Search/query failures are wrapped | YES | Fake collection raises `RuntimeError` |
| Data persists after adapter instance is closed | YES | Use temporary persistent Chroma directory |
| A second adapter can load persisted data | YES | Close first adapter, create second adapter, then `load()` |
| Full index → close → load → search lifecycle works | YES | Real Chroma persistence with deterministic fake embeddings |
| Real Ollama embeddings are used | NO — unit test | Replaced with deterministic fake embedding |
| Real Ollama service availability | NO — unit test | External-service/integration concern |
| Actual embedding quality | NO — unit test | Model/evaluation concern |
| ChromaDB internals | NO | ChromaDB is a dependency; tests verify adapter interaction |
| Python `tmp_path` behavior | NO | Pytest owns this functionality |
| `EmbeddingFunction` protocol implementation itself | NO | ChromaDB owns the protocol |
| Exact implementation of `_get_collection()` | Indirectly | Tested through `index()`, `search()`, and persistence tests |
| Exact exception type for every possible failure | NO | Adapter contract only requires failure wrapping here |
| Every possible HTTP/network failure | NO | Not relevant to this adapter's own behavior |

---

```text
# Explanation of the testing decisions

## 1. Why use fixtures?

The suite defines reusable fixtures for:

- sample corpus
- Chroma configuration
- adapter instance

This avoids repeating setup in every test.

The fixture hierarchy is intentional:

sample_corpus
      |
      +---- tests involving indexing


chroma_config
      |
      v
adapter
      |
      +---- tests involving the adapter

This keeps individual tests focused on what is being verified rather than on
constructing the same objects repeatedly.

2. Why use tmp_path?
The configuration uses:

outdir=str(tmp_path)

This is particularly important for the persistence tests.

Instead of writing Chroma data into the project's real filesystem, pytest provides
an isolated temporary directory.

This gives us:

isolation between test runs
no pollution of the repository
automatic cleanup
realistic persistence behavior
This is a good example of using real infrastructure in a controlled way rather
than mocking everything.

3. Why isn't Chroma itself completely mocked?
This is an important decision.

Most tests mock the parts of Chroma that are not relevant to the behavior being
tested.

However, these tests:

test_chroma_persistence_across_adapter_instances
test_chroma_full_lifecycle_index_close_load_search

use actual Chroma persistence.

That is deliberate.

A test such as:

index -> close -> new adapter -> load -> search

is difficult to meaningfully verify using mocks because the whole point is to
prove that data actually survives between adapter instances.

Therefore the test suite uses a hybrid strategy:

Normal unit tests
    |
    +-- fake/mocked Chroma dependencies
    |
    +-- fast and isolated


Persistence/lifecycle tests
    |
    +-- real Chroma
    +-- fake deterministic embeddings
    |
    +-- verifies actual persistence behavior

This is a strong testing decision.

Strictly speaking, the persistence tests are closer to integration/component tests
than pure unit tests because they exercise real Chroma.

4. Why fake the embedding function in persistence tests?
The persistence tests define a FakeEmbedding instead of contacting Ollama.

This isolates the behavior we actually want to test:

Chroma persistence

from behavior we do not need to test here:

Ollama embedding generation

The fake embedding returns deterministic vectors:

[[0.1, 0.2, 0.3] for _ in input]

Therefore the test does not depend on:

Ollama being running
a particular embedding model
network availability
model output
embedding latency
This makes the persistence test deterministic.

5. Why test empty corpus?
The adapter explicitly handles:

adapter.index([])

as a no-op.

The test verifies that calling index() with no data does not unexpectedly:

initialize Chroma
create resources
modify state
throw an exception
This is a boundary-condition test.

General rule:

Empty collections should be tested when the implementation has meaningful
behavior for them.

6. Why capture collection.add() arguments?
The test does not care whether Chroma internally stores the values correctly.

That is Chroma's responsibility.

Instead, it verifies the adapter's translation:

EnrichedChunk
      |
      v
Chroma_Adapter
      |
      v
collection.add(
    ids=...,
    documents=...,
    metadatas=...
)

The test protects against mistakes such as:

ids=chunk.text_content

instead of:

ids=chunk.chunk_id

or accidentally dropping metadata.

This is exactly the kind of behavior an adapter should be tested for.

7. Why test multiple chunks separately?
There is some overlap between:

test_chroma_index_adds_chunks_to_collection

and:

test_chroma_index_multiple_chunks

That is acceptable because they protect slightly different concerns.

The first verifies content correctness:

IDs
documents
metadata

The second verifies collection/batch behavior:

3 chunks in
    |
    v
3 IDs
3 documents
3 metadata entries

The second test protects against an implementation that accidentally processes
only one chunk.

8. Why test search normalization?
Chroma returns a nested structure:

{
    "ids": [["doc2"]],
    "documents": [["..."]],
    "metadatas": [[{...}]],
}

But the adapter exposes a simpler application-level structure:

[
    {
        "chunk_id": "doc2",
        "text_content": "...",
        "metadata": {...},
    }
]

This transformation is one of the adapter's responsibilities.

Therefore it deserves explicit testing.

The test verifies:

Chroma representation
        |
        v
   Chroma_Adapter
        |
        v
Application representation

9. Why test _format_results() directly?
_format_results() contains a distinct piece of logic:

raw Chroma results
        ->
normalized application results

Testing it directly makes failures easier to diagnose.

It gives us a small, focused test around the result-transformation behavior.

10. Why parametrization for empty results?
The test uses:

@pytest.mark.parametrize(
    "raw_results",
    [
        {},
        {"ids": []},
        {"ids": [[]]},
        None,
    ],
)

These inputs all represent variants of "no useful result".

They should all produce:

[]

Since the expected behavior is identical, parametrization is preferable to
creating four nearly identical test functions.

General rule:

When several inputs test the same behavior and have the same expected result,
use parametrization.

11. Why test search before initialization?
The adapter deliberately supports calling:

adapter.search(...)

before initialization and returns:

[]

This is a defensive behavior.

The test documents that callers do not need to worry about an uninitialized
adapter causing an exception.

This is especially valuable for adapters with lazy initialization.

12. Why test load() separately from index()?
index() and load() both result in initialization, but their responsibilities
are different.

Conceptually:

index()
    |
    +-- initialize
    +-- add documents


load()
    |
    +-- initialize existing storage

The tests therefore protect both public operations independently.

This makes the intended lifecycle explicit.

13. Why test close()?
The adapter manages resources:

_engine
_embedding

Therefore it has a lifecycle:

created
   |
   v
uninitialized
   |
   v
loaded/indexed
   |
   v
closed

close() should release references.

The test verifies:

assert adapter._engine is None
assert adapter._embedding is None

This protects against resource/state leakage.

14. Why test closing an uninitialized adapter?
This is a defensive lifecycle test.

A caller should generally be able to do:

adapter.close()

without first checking whether the engine exists.

The test documents that this operation is safe.

15. Why test unsupported llmprovider?
The test deliberately changes:

adapter._llmprovider = "unsupported"

and verifies that configuration fails.

This protects an important failure mode:

Unknown provider
       |
       v
Do not silently continue
       |
       v
Raise meaningful failure

Silently falling back to an unexpected provider would be much more dangerous.

16. Why test exception wrapping?
The tests:

test_chroma_index_wraps_collection_errors
test_chroma_search_wraps_collection_errors

simulate an underlying dependency failure:

raise RuntimeError("database failure")

and verify that the adapter exposes an adapter-level exception instead.

This is important because the adapter is an abstraction boundary.

Conceptually:

Chroma exception
      |
      v
Infrastructure adapter
      |
      v
Adapter-level failure

The application should not need to understand every low-level Chroma exception.

17. Why not test the exact original RuntimeError?
The adapter intentionally wraps the lower-level failure.

Therefore this is not the relevant concern:

"Does Chroma raise RuntimeError?"

That belongs to Chroma.

The relevant concern is:

"Does our adapter correctly handle a failure from its dependency?"

The fake collection gives us exactly the failure condition we need without relying
on Chroma to fail in a particular way.

18. Persistence test — why it is especially valuable
The persistence test verifies:

Adapter instance A
      |
      v
index()
      |
      v
persistent Chroma storage
      |
      v
close()

------------------------------

Adapter instance B
      |
      v
load()
      |
      v
same persistent storage
      |
      v
data exists

This verifies something ordinary mocks cannot prove:

The adapter's persistence configuration actually results in data surviving
between adapter instances.

This is one of the strongest tests in the suite because it validates an actual
system behavior rather than just method calls.

19. Full lifecycle test
The final lifecycle test verifies:

index
  ↓
close
  ↓
new adapter
  ↓
load
  ↓
search
  ↓
result
  ↓
close

Individual tests prove:

index works
close works
load works
search works

The lifecycle test proves:

index + close + load + search

work together.

This is valuable because bugs often occur at the boundaries between otherwise
correct methods.

20. Why not assert the exact search result?
The lifecycle test intentionally does:

assert result[0]["chunk_id"] in {
    "doc1",
    "doc2",
    "doc3",
}

instead of asserting that "doc2" must be returned.

This is a good decision because the fake embeddings are identical:

[0.1, 0.2, 0.3]

for every document.

Therefore semantic similarity cannot meaningfully distinguish the documents.

Asserting that doc2 must be ranked first would create a false expectation that
the test setup cannot guarantee.

The test instead verifies the meaningful invariant:

search returns a valid persisted document

This is a good example of matching the assertion to what the test actually
controls.

Architectural compromise
The adapter interacts directly with:

ChromaDB
Chroma embedding functions
Ollama-related embedding configuration
A stricter hexagonal architecture could introduce more abstractions around these
technologies.

For the current school project, that additional separation is not necessary.

The current testing strategy therefore accepts that this infrastructure adapter
is somewhat coupled to its concrete technologies.

The important architectural boundary remains:

Domain/Application
        |
        v
Domain contract / port
        |
        v
Chroma_Adapter
        |
        +---- ChromaDB
        |
        +---- embedding infrastructure

The tests preserve that boundary by keeping infrastructure knowledge inside the
adapter tests.

The same principle applies to the DSPyLanguageModelAdapter discussed earlier:
we do not need to introduce additional abstractions solely to make the tests
"more hexagonal".

The architectural compromise is intentional and documented.

Unit tests vs. integration/component tests
Not every test in this file is a pure unit test.

Most are:

Unit tests
    |
    +-- dependencies replaced by fakes/mocks
    +-- deterministic
    +-- isolated
    +-- fast

However, these two:

test_chroma_persistence_across_adapter_instances
test_chroma_full_lifecycle_index_close_load_search

exercise real Chroma persistence.

They are better described as:

Integration/component tests

because they exercise real Chroma.

They are still deterministic because the embedding dependency is replaced with a
fake.

This is not a problem. Having both levels is beneficial:

Unit tests
    |
    +-- fast feedback
    +-- adapter logic
    +-- dependency interaction


Integration/component tests
    |
    +-- real Chroma
    +-- persistence
    +-- lifecycle

If the project later grows, these tests could be moved to a separate
tests/integration/ directory.

General template extracted from these tests
For future classes, the reasoning used here can be summarized as:

1. Identify the public contract
Ask:

What does the class promise?

Test that behavior first.

2. Identify the architectural role
Determine whether the class is:

Domain entity
Domain service
Application/use-case service
Inbound adapter
Outbound adapter
Repository
External API client
This determines what should normally be mocked.

3. Test the happy path
Ask:

What happens when everything works?

4. Test meaningful boundaries
Consider:

empty input
uninitialized state
missing data
multiple values
invalid configuration
state transitions
Only add cases that represent meaningful behavior.

5. Test dependency interaction
Ask:

Does the class send the correct information to its dependency?

For an adapter, this is especially important.

6. Mock/fake dependencies that are not the subject of the test
Avoid testing Chroma when testing the adapter.

Avoid testing Ollama when testing persistence.

7. Use real infrastructure selectively
Do not mock something automatically.

If the behavior being tested is persistence, using real persistence can be more
valuable than mocking it.

8. Test failure behavior
Ask:

What happens when a dependency fails?

Verify that the class responds according to its contract.

9. Test lifecycle/state transitions
Especially important for resource-owning adapters.

Examples:

create -> load -> use -> close

or:

index -> close -> recreate -> load -> search

10. Avoid assertions on behavior the test does not control
For example, don't assert semantic search ranking when all fake embeddings are
identical.

The assertion should match the guarantees established by the test setup.

11. Don't test the dependency itself
Chroma's internals belong to Chroma.

Ollama's behavior belongs to Ollama.

The test should verify how Chroma_Adapter uses those dependencies.

12. Document architectural compromises
If an adapter is intentionally coupled to concrete infrastructure for the scope
of the project, document that decision.

Do not introduce unnecessary abstractions solely for the sake of making the tests
look more architecturally pure.

The goal is:

Good architecture + meaningful tests + appropriate complexity for the project's
scope.
