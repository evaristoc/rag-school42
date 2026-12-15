# doc_loader adapter

| Behavior | Unit test? | How |
|---|---|---|
| Non-existent source directory | Yes | Assert `DocumentSourceNotFoundError` |
| Source path is a file, not directory | Yes | Assert `DocumentSourceNotFoundError` |
| Empty directory | Yes | Assert `EmptyCorpusError` |
| Directory with only unsupported extensions | Yes | Assert `EmptyCorpusError` |
| Valid supported files are loaded | Yes | Assert corpus contents and count |
| Unsupported files are skipped | Yes | Assert unsupported filenames absent from corpus |
| Mixed valid/invalid files | Yes | Assert valid files loaded and invalid files skipped |
| File read failure | Yes | Mock `open()` and assert `DocumentReadError` |
| Read error preserves original cause | Yes | Assert `exc_info.value.__cause__` |
| File extension matching is case-insensitive | Yes | Use e.g. `.PY` and assert it is loaded |
| `max_depth=None` | Yes | Assert nested supported files are discovered |
| `max_depth=0` | Yes | Assert only root-level files are loaded |
| Positive `max_depth` | Yes | Assert files up to specified depth are loaded |
| Corpus is cleared before each load | Yes | Load twice and assert no duplicated documents |
| Skipped-file manifest is reset | Yes | Load again and assert previous entries are cleared |
| Document metadata is populated | Yes | Assert filename, filepath, extension, text content |
| Allowed extensions are applied | Yes | Mock `_set_allowed_ext()` and verify filtering |
| No valid documents after filtering | Yes | Assert `EmptyCorpusError` |
| Logging of scan/extraction | Optional | Use `caplog` to inspect log records |