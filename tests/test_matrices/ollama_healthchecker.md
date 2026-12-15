# ollama_healthchecker.py

## Test Matrix
## Revised test matrix

| Behavior | Unit test? | How |
|---|---|---|
| Default API configuration | YES | Instantiate checker and assert `api_base` and default timeout |
| Custom API configuration | YES | Instantiate with custom values and assert configuration |
| API base trailing slash is removed | YES | Instantiate with `/` and assert normalized `api_base` |
| Correct `/api/tags` endpoint is requested | YES | Mock `urllib.request.urlopen` and inspect the request URL |
| HTTP method is GET | YES | Mock `urlopen` and inspect the generated `Request` |
| Configured timeout is passed to `urlopen` | YES | Mock `urlopen` and assert `timeout` value |
| Successful HTTP request completes without exception | YES | Mock `urlopen` with a successful response |
| HTTP 4xx response is handled as an HTTP error | YES | Mock `urllib.error.HTTPError` and verify it is wrapped |
| HTTP 5xx response is handled as an HTTP error | YES | Mock `urllib.error.HTTPError` and verify it is wrapped |
| HTTP error message identifies status code | YES | Assert HTTP status appears in raised exception |
| HTTP error message identifies endpoint | YES | Assert endpoint appears in raised exception |
| Original HTTP error is preserved as `__cause__` | YES | Inspect `exception.__cause__` |
| Network/URL error is handled | YES | Mock `urllib.error.URLError` |
| Network error message identifies endpoint | YES | Assert endpoint appears in raised exception |
| Original network error is preserved as `__cause__` | YES | Inspect `exception.__cause__` |
| Timeout is handled | YES | Mock the timeout exception raised by the underlying operation |
| Timeout error message identifies endpoint | YES | Assert endpoint appears in raised exception |
| Original timeout error is preserved as `__cause__` | YES | Inspect `exception.__cause__` |
| Unexpected exception is handled | NO | Commented. It is hard to catch as such and it is possibly covered by TimeOut. Mock an unexpected exception and verify wrapping behavior |
| Unexpected exception preserves original cause | NO | Commented. It is hard to catch as such and it is possibly covered by TimeOut. Inspect `exception.__cause__` |
| Manual HTTP status inspection | NO | `urlopen()` already raises `HTTPError` for HTTP error responses |
| Actual Ollama server communication | NO — unit test | Integration test |
| Actual `/api/tags` endpoint behavior | NO — unit test | Integration test |
| `urllib.request` behavior | NO | Python standard library responsibility |
| `urllib.error.HTTPError` behavior | NO | Python standard library responsibility |
| `urllib.error.URLError` behavior | NO | Python standard library responsibility |
| Vendor-specific/domain exception translation | NOT YET | Future test once dedicated exception types are introduced |

## Testing observations and decisions

### 1. The health checker is responsible only for Ollama connectivity

`OllamaHealthChecker` is an infrastructure component.

Its responsibility is:

    "Can I successfully communicate with the configured Ollama endpoint?"

It should therefore test the HTTP/network interaction, but it should not contain
business logic or knowledge about how an application should react to failure.

---

### 2. HTTP errors and connectivity errors are different

The previous implementation treated every failure as:

    "Ollama server unreachable"

This was misleading because an HTTP error such as HTTP 500 means that the
server was reached and returned an error response.

The revised implementation distinguishes:

    HTTPError
        -> Ollama responded, but with an HTTP error

    URLError
        -> The request could not be completed at the URL/network level

    TimeoutError
        -> The operation exceeded the expected time

This distinction should therefore be reflected in the unit tests.

---

### 3. No manual `response.status` test is required

The implementation no longer contains:

    if response.status != 200:
        ...

This is intentional.

`urllib.request.urlopen()` already raises `HTTPError` for HTTP error
responses, so manually checking the status would duplicate behavior already
provided by the standard library.

The test suite should therefore verify our handling of `HTTPError`, rather
than test Python's ability to detect HTTP errors.

---

### 4. Exception chaining is part of the current contract

The implementation uses:

    raise Exception(...) from err

This is Python's exception chaining mechanism.

The tests should therefore verify not only the new error message but also:

    raised_exception.__cause__ is original_exception

This ensures that the adapter/checker provides a cleaner error message while
still preserving the original technical failure for debugging.

---

### 5. We are testing our error translation, not `urllib`

The test should NOT ask:

    "Does urllib raise HTTPError?"

That is the standard library's responsibility.

Instead, it should ask:

    "When urllib raises HTTPError, does OllamaHealthChecker translate/wrap it
     correctly and preserve the original error?"

The same principle applies to `URLError` and timeout exceptions.

---

### 6. Unexpected exceptions are worth testing

Although we explicitly handle known urllib exceptions, an unexpected exception
could still occur.

The current implementation has a design decision to make here:

    Option A:
        Catch unexpected Exception as well and wrap it.

    Option B:
        Allow unexpected exceptions to propagate unchanged.

If the implementation currently catches generic `Exception`, the test suite
should document that behavior.

However, this should be reconsidered when the project introduces dedicated
exception types.

---

### 7. Real Ollama communication is intentionally excluded

A unit test must not require:

    Ollama running
    a particular model installed
    localhost:11434 available
    network connectivity
    a particular machine configuration

Those belong in integration tests.

The unit tests should replace `urllib.request.urlopen` with a mock/fake.

This makes the tests:

    fast
    deterministic
    isolated
    executable in CI without Ollama

---

### 8. Exception translation is still incomplete

The current implementation uses:

    raise Exception(...) from err

This is exception wrapping/chaining, but it is not yet a strong architectural
exception translation strategy.

A future version could introduce dedicated exceptions such as:

    OllamaUnavailable
    OllamaHealthCheckFailed
    OllamaHealthCheckTimeout

and then the tests should assert those concrete exception types.

For example:

    urllib.error.URLError
            ↓
    OllamaUnavailable
            ↓
    __cause__ = original URLError

That would give the application layer something meaningful to react to without
knowing about urllib.

---

### 9. The adapter and health checker should have separate test responsibilities

`OllamaHealthChecker` tests:

    urllib
       ↓
    Ollama endpoint
       ↓
    health-check result/error

`DSPyLanguageModelAdapter` tests:

    health checker
       ↓
    adapter
       ↓
    ILanguageModelProvider contract

Therefore the DSPy adapter tests should NOT repeat tests for:

    HTTP 200
    HTTP 500
    URLError
    timeout
    /api/tags

Those belong to `OllamaHealthChecker`.

The adapter only needs to verify that it correctly delegates to the health
checker and reacts to the result/error according to its own contract.
