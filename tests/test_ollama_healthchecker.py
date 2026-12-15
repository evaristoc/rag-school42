import urllib.error
import urllib.request

import pytest

from src.infrastructure.pipeline.clients.ollama_healthchecker import (
    OllamaHealthChecker,
)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def test_default_configuration():
    """Verify the documented default API endpoint and timeout."""
    checker = OllamaHealthChecker()

    assert checker.api_base == "http://localhost:11434"
    assert checker.timeout_seconds == 2.0


def test_custom_configuration():
    """Verify custom API endpoint and timeout are preserved."""
    checker = OllamaHealthChecker(
        api_base="http://ollama.example.com:12345",
        timeout_seconds=5.0,
    )

    assert checker.api_base == "http://ollama.example.com:12345"
    assert checker.timeout_seconds == 5.0


def test_api_base_trailing_slash_is_removed():
    """Verify the API base is normalized by removing trailing slashes."""
    checker = OllamaHealthChecker(
        api_base="http://localhost:11434/"
    )

    assert checker.api_base == "http://localhost:11434"


def test_api_base_multiple_trailing_slashes_are_removed():
    """Verify all trailing slashes are removed."""
    checker = OllamaHealthChecker(
        api_base="http://localhost:11434///"
    )

    assert checker.api_base == "http://localhost:11434"


# ---------------------------------------------------------------------------
# HTTP request construction
# ---------------------------------------------------------------------------


def test_check_health_uses_api_tags_endpoint(monkeypatch):
    """Verify health checks target Ollama's /api/tags endpoint."""
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            pass

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        fake_urlopen,
    )

    checker = OllamaHealthChecker(
        api_base="http://localhost:11434"
    )

    checker.check_health()

    assert captured["request"].full_url == (
        "http://localhost:11434/api/tags"
    )


def test_check_health_uses_get_method(monkeypatch):
    """Verify the health request uses HTTP GET."""
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            pass

    def fake_urlopen(request, timeout):
        captured["request"] = request
        return FakeResponse()

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        fake_urlopen,
    )

    checker = OllamaHealthChecker()

    checker.check_health()

    assert captured["request"].method == "GET"


def test_check_health_uses_configured_timeout(monkeypatch):
    """Verify the configured timeout is passed to urlopen."""
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            pass

    def fake_urlopen(request, timeout):
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        fake_urlopen,
    )

    checker = OllamaHealthChecker(
        timeout_seconds=7.5
    )

    checker.check_health()

    assert captured["timeout"] == 7.5


# ---------------------------------------------------------------------------
# Successful health checks
# ---------------------------------------------------------------------------


def test_check_health_succeeds_for_successful_response(monkeypatch):
    """
    Verify a successful urlopen call completes without raising.

    No response.status assertion is made here because the implementation
    intentionally relies on urllib's HTTPError behavior instead of manually
    checking the status code.
    """
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            pass

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: FakeResponse(),
    )

    checker = OllamaHealthChecker()

    # Successful completion is the contract of check_health().
    assert checker.check_health() is None


# ---------------------------------------------------------------------------
# HTTP errors
# ---------------------------------------------------------------------------


def test_check_health_wraps_http_4xx_error(monkeypatch):
    """Verify an HTTP 4xx error is wrapped with useful context."""
    original_error = urllib.error.HTTPError(
        url="http://localhost:11434/api/tags",
        code=404,
        msg="Not Found",
        hdrs=None,
        fp=None,
    )

    def fake_urlopen(request, timeout):
        raise original_error

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        fake_urlopen,
    )

    checker = OllamaHealthChecker()

    with pytest.raises(
        Exception,
        match=r"HTTP 404",
    ):
        checker.check_health()


def test_check_health_wraps_http_5xx_error(monkeypatch):
    """Verify an HTTP 5xx error is wrapped with useful context."""
    original_error = urllib.error.HTTPError(
        url="http://localhost:11434/api/tags",
        code=500,
        msg="Internal Server Error",
        hdrs=None,
        fp=None,
    )

    def fake_urlopen(request, timeout):
        raise original_error

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        fake_urlopen,
    )

    checker = OllamaHealthChecker()

    with pytest.raises(
        Exception,
        match=r"HTTP 500",
    ):
        checker.check_health()


def test_check_health_http_error_identifies_endpoint(monkeypatch):
    """Verify HTTP error messages contain the failing endpoint."""
    endpoint = "http://localhost:11434/api/tags"

    original_error = urllib.error.HTTPError(
        url=endpoint,
        code=503,
        msg="Service Unavailable",
        hdrs=None,
        fp=None,
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker()

    with pytest.raises(
        Exception,
        match=r"http://localhost:11434/api/tags",
    ):
        checker.check_health()


def test_check_health_preserves_http_error_as_cause(monkeypatch):
    """Verify the original HTTPError is preserved through exception chaining."""
    original_error = urllib.error.HTTPError(
        url="http://localhost:11434/api/tags",
        code=500,
        msg="Internal Server Error",
        hdrs=None,
        fp=None,
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker()

    with pytest.raises(Exception) as exc_info:
        checker.check_health()

    assert exc_info.value.__cause__ is original_error


# ---------------------------------------------------------------------------
# Network / URL errors
# ---------------------------------------------------------------------------


def test_check_health_wraps_url_error(monkeypatch):
    """Verify network/URL failures are wrapped by the health checker."""
    original_error = urllib.error.URLError(
        "Connection refused"
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker()

    with pytest.raises(
        Exception,
        match=r"Ollama server is unreachable",
    ):
        checker.check_health()


def test_check_health_url_error_identifies_endpoint(monkeypatch):
    """Verify network errors contain the configured endpoint."""
    endpoint = "http://ollama.example.com:12345/api/tags"

    original_error = urllib.error.URLError(
        "Connection refused"
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker(
        api_base="http://ollama.example.com:12345"
    )

    with pytest.raises(
        Exception,
        match=r"http://ollama.example.com:12345/api/tags",
    ):
        checker.check_health()


def test_check_health_preserves_url_error_as_cause(monkeypatch):
    """Verify the original URLError is preserved through exception chaining."""
    original_error = urllib.error.URLError(
        "Connection refused"
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker()

    with pytest.raises(Exception) as exc_info:
        checker.check_health()

    assert exc_info.value.__cause__ is original_error


# ---------------------------------------------------------------------------
# Timeout errors
# ---------------------------------------------------------------------------


def test_check_health_wraps_timeout_error(monkeypatch):
    """Verify a timeout is translated into a health-check failure."""
    original_error = TimeoutError(
        "timed out"
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker()

    with pytest.raises(
        Exception,
        match=r"Ollama health check timed out",
    ):
        checker.check_health()


def test_check_health_timeout_identifies_endpoint(monkeypatch):
    """Verify timeout errors contain the configured endpoint."""
    endpoint = "http://localhost:11434/api/tags"

    original_error = TimeoutError(
        "timed out"
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker()

    with pytest.raises(
        Exception,
        match=r"http://localhost:11434/api/tags",
    ):
        checker.check_health()


def test_check_health_preserves_timeout_as_cause(monkeypatch):
    """Verify the original timeout is preserved through exception chaining."""
    original_error = TimeoutError(
        "timed out"
    )

    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: (_ for _ in ()).throw(original_error),
    )

    checker = OllamaHealthChecker()

    with pytest.raises(Exception) as exc_info:
        checker.check_health()

    assert exc_info.value.__cause__ is original_error


# # ---------------------------------------------------------------------------
# # Unexpected errors
# # ---------------------------------------------------------------------------


# def test_check_health_wraps_unexpected_exception(monkeypatch):
#     """
#     Verify unexpected exceptions are also wrapped.

#     This reflects the current implementation's generic Exception handling.
#     Whether this remains desirable should be reconsidered when dedicated
#     infrastructure exceptions are introduced.
#     """
#     original_error = RuntimeError(
#         "unexpected failure"
#     )

#     monkeypatch.setattr(
#         urllib.request,
#         "urlopen",
#         lambda request, timeout: (_ for _ in ()).throw(original_error),
#     )

#     checker = OllamaHealthChecker()

#     with pytest.raises(
#         Exception,
#         match=r"Ollama",
#     ):
#         checker.check_health()


# def test_check_health_preserves_unexpected_exception_as_cause(monkeypatch):
#     """Verify unexpected errors are preserved through exception chaining."""
#     original_error = RuntimeError(
#         "unexpected failure"
#     )

#     monkeypatch.setattr(
#         urllib.request,
#         "urlopen",
#         lambda request, timeout: (_ for _ in ()).throw(original_error),
#     )

#     checker = OllamaHealthChecker()

#     with pytest.raises(Exception) as exc_info:
#         checker.check_health()

#     assert exc_info.value.__cause__ is original_error


# ---------------------------------------------------------------------------
# Intentionally excluded from this unit-test suite
# ---------------------------------------------------------------------------
#
# The following are deliberately NOT tested here:
#
# 1. Actual Ollama communication
#       -> Integration test.
#
# 2. Whether Ollama's /api/tags endpoint really exists
#       -> Integration/system test.
#
# 3. Whether urllib correctly raises HTTPError
#       -> Python standard library responsibility.
#
# 4. Whether urllib correctly raises URLError
#       -> Python standard library responsibility.
#
# 5. Whether urllib correctly handles HTTP status codes
#       -> Python standard library responsibility.
#
# 6. Domain/application behavior after a health-check failure
#       -> Application/use-case tests.
#
# 7. Dedicated exception types
#       -> Not implemented yet.
#
# Current architectural note:
#
#     urllib exception
#          |
#          v
#     OllamaHealthChecker
#          |
#          v
#     generic Exception
#          |
#          +---- __cause__ = original exception
#
# Future target:
#
#     urllib exception
#          |
#          v
#     Ollama-specific infrastructure exception
#          |
#          +---- __cause__ = original exception
#
# The tests involving generic Exception should then be revised to assert
# the dedicated exception types.
