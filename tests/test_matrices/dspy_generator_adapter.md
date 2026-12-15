## dspy_generator_adapter

-: unchanged
m: modified
a: added
r: removed



### first test matrix

| Behavior | Unit test? | How | Status |
|---|---|---|---|
| Generator can be instantiated with an LLM gateway | YES | Provide a fake gateway and instantiate `DSPy_Generator_Adapter` | a |
| `generate_answer()` produces an answer for valid query/context | YES | Mock the DSPy predictor and gateway engine, then assert returned answer | a |
| `generate_answer()` passes the query to the predictor | YES | Fake predictor records `query` argument | a |
| `generate_answer()` formats context chunks for the predictor | YES | Fake predictor records `context` argument and assert formatted chunks | a |
| `generate_answer()` obtains the underlying engine from the gateway | YES | Fake gateway records `get_underlying_engine()` call | a |
| Empty query is rejected | YES | Call with `""` or whitespace and assert `LanguageModelResponseError` | a |
| Empty context is rejected | YES | Call with an empty context list and assert `LanguageModelResponseError` | a |
| Invalid/empty formatted context is rejected | YES | Provide context items without valid chunks/text and assert `LanguageModelResponseError` | a |
| DSPy prediction failures are translated to `LanguageModelMiddlewareError` | YES | Fake predictor raises an unexpected exception | a |
| Existing `LanguageModelError` propagates unchanged | YES | Fake predictor raises `LanguageModelError` | a |
| Missing/empty answer payload is rejected | YES | Fake predictor returns response without a valid `answer` | a |
