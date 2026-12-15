# bm25 adapter

| Behavior | Unit test? | How |
|---|---|---|
| Index valid corpus | Yes | Assert `_engine` is initialized and registry matches corpus |
| Registry preserves chunk IDs | Yes | Assert registry entries contain expected `chunk_id` values |
| Empty corpus | Yes | Assert `index([])` leaves engine and registry unchanged |
| Tokenization/indexing failure | Yes | Mock `_tokenize()` or engine and assert `LexicalStoreIndexingError` |
| Indexing error preserves original cause | Yes | Assert `exc_info.value.__cause__` |
| Save indexed corpus | Yes | Assert BM25 files and `text_registry.json` are created |
| Save before indexing | Yes | Assert expected error behavior — currently `RuntimeError` |
| Save failure | Yes | Mock engine/file operation and assert `LexicalStoreSaveError` |
| Load valid persisted index | Yes | Save, create fresh adapter, load, assert engine and registry |
| Load missing files/directory | Yes | Assert `LexicalStoreLoadError` |
| Load invalid/corrupted payload | Yes | Mock/load invalid data and assert `LexicalStoreLoadError` |
| Load error preserves original cause | Yes | Assert `exc_info.value.__cause__` |
| Search indexed corpus | Yes | Assert query returns expected registry entry |
| Search without index | Yes | Assert empty list |
| Query/tokenization failure | Yes | Mock `_tokenize()` and assert `LexicalStoreQueryError` |
| Retrieval failure | Yes | Mock `_engine.retrieve()` and assert `LexicalStoreQueryError` |
| Search result maps numeric index to registry | Yes | Assert returned `chunk_id` matches expected registry entry |
| Invalid registry index is ignored | Yes | Mock retrieval returning out-of-range index and assert it is excluded |
| Full save → load → search lifecycle | Yes | Persist, reload, query, assert expected result |
| Engine tag | Yes | Assert `engine_tag == "bm25"` |
