# DSPy_LLM_Gateway — Unit Test Design
IN: dspy_lllm_gateway.py

## Revision

-: unchanged
m: modified
a: added
r: removed
| Behavior | Unit test? | How | Status |
|---|---|---|---|
| Default model/API configuration | YES | Instantiate gateway and assert `model_name` and `api_base` | - |
| Custom model/API configuration | YES | Instantiate gateway with custom values and assert configuration | - |
| Default `OllamaHealthChecker` is created | YES | Mock/replace `OllamaHealthChecker` and verify it receives `api_base` | - |
| Injected health checker is used | YES | Provide a fake health checker and verify `check_health()` is called | - |
| Injected LM is used | YES | Provide a fake LM and verify the gateway calls it | - |
| DSPy LM is created when no LM is injected | YES | Mock `dspy.LM` and verify construction arguments | - |
| `is_healthy()` returns `True` when health checker succeeds | YES | Fake health checker returns normally | - |
| `is_healthy()` propagates `LanguageModelError` | YES | Fake health checker raises a `LanguageModelError` and assert the same error propagates | - |
| `is_healthy()` does not translate `LanguageModelError` | YES | Assert exception type remains `LanguageModelError` | - |
| `request_completion()` rejects an empty prompt | YES | Call with `""` or whitespace and assert `LanguageModelResponseError` | m |
| Empty prompt includes generation context | YES | Inspect exception context for `stage="generation"` and `operation="request_completion"` | m |
| `request_completion()` returns first LM output | YES | Fake LM returns multiple outputs and assert first is returned | m |
| `request_completion()` converts first non-string output to string | YES | Fake LM returns a non-string value and assert `str(...)` result | m |
| `request_completion()` passes prompt unchanged | YES | Fake LM records the prompt | m |
| Empty LM output list raises `LanguageModelResponseError` | YES | Fake LM returns `[]` and assert exception | m |
| Empty-output error identifies configured model | YES | Assert model name appears in exception message | m |
| Empty-output error contains response-state context | YES | Assert `response_state="empty"` | m |
| Whitespace-only LM response raises `LanguageModelResponseError` | YES | Fake LM returns `"   "` and assert exception | m |
| Whitespace-only response contains response-state context | YES | Assert `response_state="whitespace_only"` | m |
| Connection failures are translated to `LLMEngineConnectionError` | YES | Fake LM raises `ConnectionError`, `TimeoutError`, or `OSError` | m |
| Connection error identifies configured endpoint | YES | Assert `api_base` appears in exception/context | m |
| Connection error preserves original exception as cause | YES | Inspect `__cause__` | m |
| DSPy/framework failures are translated to `LanguageModelMiddlewareError` | YES | Fake LM raises an unrelated `Exception` | m |
| Middleware error identifies configured model | YES | Assert model name appears in exception message | m |
| Middleware error preserves original exception as cause | YES | Inspect `__cause__` | m |
| Explicit `LanguageModelError` is propagated unchanged by `request_completion()` | YES | Fake LM raises a `LanguageModelError` and assert the same error propagates | m |
| `get_underlying_engine()` returns the injected LM | YES | Inject a fake LM and assert the exact same instance is returned | a |
| `get_underlying_engine()` returns the internally-created DSPy LM | YES | Mock `dspy.LM`, instantiate gateway, and assert the created instance is returned | a |
| Real DSPy communication | NO — unit test | Integration test | - |
| Real Ollama health check | NO — unit test | Integration test | - |
| DSPy's LM behavior | NO | DSPy responsibility | - |
| Ollama's health endpoint behavior | NO | `OllamaHealthChecker` responsibility | - |
| Vendor-specific exception translation beyond defined categories | NO | Only explicitly classified connection/framework failures are tested here | - |



## Revision

instead of:
Propagate LanguageModelError → the adapter says: “This is already an application-level LLM error. I don't need to reinterpret it.”
This preserves the original error category.

my current model says:
Wrap it as LanguageModelMiddlewareError → the adapter says: “Anything unexpected coming out of DSPy is a middleware/framework failure.”
The adapter deliberately reclassifies it.

| Behavior | Unit test? | How |
|---|---|---|
| Default model/API configuration | YES | Instantiate adapter and assert `model_name` and `api_base` |
| Custom model/API configuration | YES | Instantiate with custom values and assert configuration |
| Default `OllamaHealthChecker` is created | YES | Mock/replace `OllamaHealthChecker` and verify it receives `api_base` |
| Injected health checker is used | YES | Provide a fake health checker and verify `check_health()` is called |
| Injected LM is used | YES | Provide a fake LM and verify the adapter calls it |
| DSPy LM is created when no LM is injected | YES | Mock `dspy.LM` and verify construction arguments |
| `is_healthy()` returns `True` when health checker succeeds | YES | Fake health checker returns normally |
| `is_healthy()` propagates `LanguageModelError` | YES | Fake health checker raises a `LanguageModelError` and assert the same error propagates |
| `is_healthy()` does not translate `LanguageModelError` | YES | Assert exception type remains `LanguageModelError` |
| `generate()` rejects an empty prompt | YES | Call with `""` or whitespace and assert `LanguageModelResponseError` |
| Empty prompt includes generation context | YES | Inspect exception context for `stage="generation"` and `operation="generate"` |
| `generate()` returns first LM output | YES | Fake LM returns multiple outputs and assert first is returned |
| `generate()` converts first non-string output to string | YES | Fake LM returns a non-string value and assert `str(...)` result |
| `generate()` passes prompt unchanged | YES | Fake LM records the prompt |
| Empty LM output list raises `LanguageModelResponseError` | YES | Fake LM returns `[]` |
| Empty-output error identifies configured model | YES | Assert model name appears in exception message |
| Empty-output error contains response-state context | YES | Assert `response_state="empty"` |
| Whitespace-only LM response raises `LanguageModelResponseError` | YES | Fake LM returns `"   "` |
| Whitespace-only response contains response-state context | YES | Assert `response_state="whitespace_only"` |
| Connection failures are translated to `LLMEngineConnectionError` | YES | Fake LM raises `ConnectionError`, `TimeoutError`, or `OSError` |
| Connection error identifies configured endpoint | YES | Assert `api_base` appears in exception/context |
| Connection error preserves original exception as cause | YES | Inspect `__cause__` |
| DSPy/framework failures are translated to `LanguageModelMiddlewareError` | YES | Fake LM raises an unrelated `Exception` |
| Middleware error identifies configured model | YES | Assert model name appears in exception message |
| Middleware error preserves original exception as cause | YES | Inspect `__cause__` |
| Explicit `LanguageModelError` is not re-wrapped by `generate()` | YES | Fake LM raises a `LanguageModelError` and verify current policy/propagation |
| Real DSPy communication | NO — unit test | Integration test |
| Real Ollama health check | NO — unit test | Integration test |
| DSPy's LM behavior | NO | DSPy responsibility |
| Ollama's health endpoint behavior | NO | `OllamaHealthChecker` responsibility |
| Vendor-specific exception translation beyond defined categories | NO | Only explicitly classified connection/framework failures are tested here |


## Revised test matrix after observations below about excesive coupling

| Behavior | Unit test? | How |
|---|---|---|
| Default model/API configuration | YES | Instantiate adapter and assert `model_name` and `api_base` |
| Custom model/API configuration | YES | Instantiate with custom values and assert configuration |
| Default `OllamaHealthChecker` is created | YES | Mock/replace `OllamaHealthChecker` and verify it receives `api_base` |
| Injected health checker is used | YES | Provide a fake health checker and verify `check_health()` is called |
| Injected LM is used | YES | Provide a fake LM and verify the adapter calls it |
| DSPy LM is created when no LM is injected | YES | Mock `dspy.LM` and verify construction arguments |
| `is_healthy()` returns `True` when health checker succeeds | YES | Fake health checker returns normally |
| `is_healthy()` raises when health checker fails | YES | Fake health checker raises an exception |
| Health-check error preserves original exception as cause | YES | Use `pytest.raises(...)` and inspect `__cause__` |
| `is_healthy()` uses the configured health checker | YES | Inject fake checker and track invocation |
| `generate()` returns first LM output | YES | Fake LM returns multiple outputs |
| `generate()` passes prompt unchanged | YES | Fake LM records the prompt |
| `generate()` raises when LM returns no outputs | YES | Fake LM returns `[]` |
| Empty-generation error has original exception as cause | YES | Inspect `__cause__` |
| `generate()` wraps LM failures | YES | Fake LM raises an exception |
| Generation error preserves original exception as cause | YES | Inspect `__cause__` |
| Generation error identifies configured model | YES | Assert model name appears in exception message |
| Health error identifies configured endpoint | YES | Assert API endpoint appears in exception message |
| Real DSPy communication | NO — unit test | Integration test |
| Real Ollama health check | NO — unit test | Integration test |
| DSPy's LM behavior | NO | DSPy responsibility |
| Ollama's health endpoint behavior | NO | `OllamaHealthChecker` responsibility |
| Vendor-specific exception translation | NOT YET | Future test once explicit exception types are introduced |



## 1. Class under test

`DSPyLanguageModelAdapter`

### Architectural role

This class is an **outbound/infrastructure adapter**.

It implements the domain/application port:

`ILanguageModelProvider`

Its responsibility is to translate the application's generic language-model operations into infrastructure-specific operations using:

- DSPy
- Ollama
- HTTP communication with Ollama's API

The unit tests should therefore verify that the adapter correctly implements the
`ILanguageModelProvider` contract **without requiring a real Ollama server or real
DSPy model**.


> NOTE:
> `DSPyLanguageModelAdapter` currently depends directly on both DSPy and Ollama-related
> infrastructure concerns.
>
> In a stricter hexagonal architecture, these responsibilities could potentially be
> separated further behind additional infrastructure abstractions.
>
> However, for this school project, this separation would add complexity without
> providing enough practical value at the current stage.
>
> Therefore, the current decision is to keep DSPy and Ollama together inside the
> infrastructure adapter.
>
> The unit tests acknowledge this compromise rather than trying to "fix" it:
>
> - DSPy is mocked at the adapter boundary.
> - Ollama HTTP communication is mocked.
> - No real Ollama instance is required by the unit tests.
> - The domain/application layers remain dependent only on `ILanguageModelProvider`.
>
> This means that the adapter itself is somewhat tightly coupled to its concrete
> infrastructure technologies, but that coupling remains contained inside the
> infrastructure layer.
>
> This is considered an acceptable trade-off for the current scope of the project.
>
> If the project were expanded, or if multiple LLM technologies/providers had to be
> supported, this would be a good candidate for further decomposition.

Why this affects the tests
Because DSPy and Ollama remain together in this adapter, the tests intentionally
mock both kinds of infrastructure dependency:

# DSPy dependency
@patch("...dspy.LM")
@patch("...dspy.configure")

# Ollama/HTTP dependency
@patch("...urllib.request.urlopen")
@patch("...urllib.request.Request")

## Important distinction for future refactoring
If later we decide to introduce something like:

>IDSPyClient

>IOllamaHealthClient

the tests should change accordingly.

---

# 2. Port contract

The port defines only two behaviors:

```python
is_healthy() -> bool
generate(prompt: str) -> str
```

| Behavior | Unit test? | How |
|---|---|---|
| Default model/API configuration | ✅ | Mock DSPy |
| Custom model/API configuration | ✅ | Mock DSPy |
| `dspy.LM` constructed correctly | ✅ | Mock |
| `dspy.configure()` called | ✅ | Mock |
| Ollama health returns `True` for HTTP 200 | ✅ | Mock `urlopen` |
| Ollama health returns `False` for non-200 | ✅ | Mock `urlopen` |
| Ollama health returns `False` on connection error | ✅ | Mock `urlopen` |
| Ollama health returns `False` on timeout | ✅ | Mock `urlopen` |
| `generate()` returns first DSPy output | ✅ | Mock LM |
| `generate()` returns `""` when no outputs | ✅ | Mock LM |
| `generate()` passes prompt unchanged | ✅ | Mock LM |
| Real Ollama communication | ❌ Unit test | Integration test |

5. Why mock DSPy?
The constructor contains:

self.lm = dspy.LM(
    f"ollama/{self.model_name}",
    api_base=self.api_base
)

If we don't mock this, merely constructing the class may require:

DSPy to be configured correctly
Ollama to be available
a valid model configuration
That would make a unit test depend on infrastructure.

Instead:

@patch("infrastructure.adapters.dspy_llmprovider.dspy.LM")

allows us to verify:

Application configuration
        |
        v
DSPyLanguageModelAdapter
        |
        v
"dspy.LM(...)"  <-- verify correct translation

This is exactly what we want from an adapter test.

6. Why test the default configuration?
The constructor defines:

model_name: str = "qwen3:0.6b"
api_base: str = "http://localhost:11434"

These are actual decisions made by this adapter.

If someone later changes:

"qwen3:0.6b"

to:

"some-other-model"

the application may still run but use a different model.

The test therefore protects an intentional default.

This is useful infrastructure behavior, even though it isn't part of the domain.

7. Why test custom configuration?
The adapter allows:

DSPyLanguageModelAdapter(
    model_name="llama3.2",
    api_base="http://ollama:11434"
)

Therefore the test verifies that the constructor does not accidentally ignore
those parameters.

Expected translation:

model_name = "llama3.2"
api_base = "http://ollama:11434"

                |
                v

dspy.LM(
    "ollama/llama3.2",
    api_base="http://ollama:11434"
)

This is particularly important because the adapter is responsible for translating
application configuration into DSPy-specific configuration.

8. Why test dspy.configure()?
The constructor contains:

dspy.configure(lm=self.lm)

This is a global DSPy configuration side effect.

It is not part of ILanguageModelProvider.

Therefore:

Port contract
    |
    +-- is_healthy()
    |
    +-- generate()

Infrastructure implementation
    |
    +-- DSPy construction
    |
    +-- DSPy global configuration

We test it because the adapter explicitly owns this infrastructure setup.

IMPORTANT:

This test is more tightly coupled to the implementation than the
generate() and is_healthy() tests.

If the architecture later changes so that DSPy configuration happens elsewhere,
this test should probably be removed or moved.

9. is_healthy() — HTTP 200
Current implementation:

return response.status == 200

Therefore:

HTTP 200
   |
   v
True

This is a direct behavioral requirement of the current adapter.

Test it.

10. is_healthy() — non-200
For example:

HTTP 500
HTTP 404
HTTP 503

The implementation says:

response.status == 200

Therefore every non-200 response should result in:

False

We do not need separate tests for 404, 500 and 503 unless different behavior is
introduced later.

One representative non-200 case is enough because the implementation treats
all non-200 responses identically.

This is an important testing principle:

Don't create multiple tests for equivalent branches unless the cases have
different business meaning.

11. is_healthy() — connection failure
Ollama may not be running.

For example:

urllib
  |
  X Connection refused

The implementation explicitly does:

except Exception:
    return False

Therefore the contract of this adapter is:

Infrastructure failure
        |
        v
is_healthy()
        |
        v
False

The exception should NOT escape.

Therefore this behavior deserves a test.

12. is_healthy() — timeout
Timeout is another realistic infrastructure failure.

The code explicitly catches it:

except Exception:
    return False

Therefore:

Ollama doesn't respond within 2 seconds
                 |
                 v
             timeout
                 |
                 v
              False

This is worth testing separately from a connection failure because timeout
represents a different operational failure mode.

It also documents why the timeout exists.

13. Why NOT test every possible exception?
We don't need:

ConnectionError
TimeoutError
OSError
HTTPError
URLError
RuntimeError
ValueError
...

The implementation deliberately handles all of them through:

except Exception:
    return False

Testing every concrete exception would create repetitive tests and couple the
test suite unnecessarily to implementation details.

Representative infrastructure failures are sufficient.

IMPORTANT ARCHITECTURAL NOTE:

Catching Exception is a design decision worth reviewing.

It is convenient for a health check because the method's contract is simply:

bool

But broad exception handling can hide programming errors.

If the project becomes more sophisticated, consider catching the specific
network-related exceptions instead.

14. generate() — successful output
The implementation is:

outputs = self.lm(prompt)
return outputs[0] if outputs else ""

Therefore the normal path is:

prompt
  |
  v
DSPy LM
  |
  v
["response", ...]
  |
  v
"response"

The test verifies that the adapter exposes the first DSPy output through the
generic str return type expected by the port.

15. Why only the first output?
The adapter currently implements:

outputs[0]

Therefore the current contract exposed by this adapter is:

DSPy outputs:
[
    output_1,
    output_2,
    output_3
]

        |
        v

Provider result:
output_1

We should test the current intended behavior.

However, this is an architectural decision worth documenting.

If ILanguageModelProvider.generate() is supposed to represent a single
completion, this is reasonable.

If the application eventually needs multiple candidates, the port should probably
change instead of exposing DSPy's list directly from the adapter.

16. generate() — empty output
The implementation explicitly handles:

if outputs

Therefore:

[]

becomes:

""

This branch must be tested because it represents a deliberate behavior.

Without this test, someone could later simplify the implementation to:

return outputs[0]

and introduce an IndexError.

17. generate() — prompt unchanged
The adapter receives:

prompt: str

It should delegate it to DSPy:

self.lm(prompt)

We therefore verify:

mock_lm.return_value.assert_called_once_with(prompt)

This is important because the adapter should not silently:

modify the prompt
add instructions
trim content
format the prompt
inject domain behavior
Those responsibilities belong elsewhere.

The adapter should translate the invocation to the underlying technology.

18. Why don't we test prompt quality?
We should NOT write:

assert "good answer" in result

or:

assert "Python" in result

for a unit test.

The actual LLM output is not the responsibility of this adapter.

Testing the quality of generated content requires:

a real model
integration testing
evaluation criteria
potentially deterministic fixtures or an evaluation framework
That is a different testing problem.

The unit test only asks:

Did the adapter correctly delegate the request and translate the result?

19. Why don't we test real Ollama here?
This would be an integration test:

adapter = DSPyLanguageModelAdapter()
result = adapter.generate("...")

It depends on external infrastructure.

Therefore keep it separate:

tests/
├── unit/
│   └── infrastructure/
│       └── adapters/
│           └── test_dspy_llmprovider.py
│
└── integration/
    └── infrastructure/
        └── adapters/
            └── test_ollama_dspy_provider.py

Unit tests should be:

fast
deterministic
isolated
runnable without external services
Integration tests should verify:

Your adapter
    +
DSPy
    +
Ollama
    +
actual model

20. Important test-design principle
For every test, ask:

What behavior am I protecting?

Good:

"generate delegates the prompt to the configured LM."

Good:

"is_healthy returns False when the provider cannot be reached."

Less valuable:

"self.api_base is assigned to self.api_base."

The latter tests an implementation detail rather than meaningful behavior.

21. Test priority
If time is limited, prioritize the tests in this order:

Highest priority
generate() returns the generated output
generate() passes the prompt to DSPy
generate() handles empty output
is_healthy() returns True for healthy Ollama
is_healthy() returns False for unavailable Ollama
is_healthy() returns False for timeout
Medium priority
Custom model configuration
Custom API URL
Non-200 response
Lower priority / implementation protection
dspy.LM exact construction
dspy.configure() exact invocation
This ordering reflects the difference between contract behavior and
implementation details.

