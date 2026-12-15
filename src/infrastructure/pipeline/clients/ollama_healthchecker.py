import subprocess
import time
import json
import logging
import http.client
import urllib.error
import urllib.request
from contextlib import contextmanager
from urllib.parse import urlparse
from typing import Generator
from src.errors.base_errors import ErrorContext
from src.errors.domain_errors import (
                        LLMEngineHealthCheckError,
                        LLMEngineConnectionError,
                        LLMEngineHTTPError,)
from src.errors.context_decorator import error_contextualizer
from src.domain.contracts.validation.valid_inputfolder import (
    ValidGeneratorConfig)
from src.domain.ports.clients.healthchecker_interface import IHealthChecker
from src.config.console import console


logger = logging.getLogger(__name__)


class OllamaHealthChecker(IHealthChecker):
    """Infrastructure client dedicated to verifying Ollama inference server
    connectivity."""

    def __init__(
        self,
        config: ValidGeneratorConfig,
        timeout_seconds: float = 2.0,
    ):
        if config.api_base is not None:
            self.api_base = config.api_base.rstrip("/")
        else:
            raise LLMEngineHTTPError(
               "Failed to connect to LLM. api base is None."
            )
        self.model_name = config.llm_model
        self.timeout_seconds = timeout_seconds

    @error_contextualizer(stage="llm_connection", operation="health_check")
    def check_health(self) -> bool:
        """Pings Ollama endpoint and raises a standard Exception with cause on
        failure."""
        console.print("[bold blue] Checking Ollama Server Health[/bold blue]")
        parsedurl = urlparse(self.api_base)
        endpoint = f"{parsedurl.scheme}://{parsedurl.netloc}/api/tags"
        try:
            req = urllib.request.Request(endpoint, method="GET")
            with urllib.request.urlopen(
                req,
                timeout=self.timeout_seconds,
            ) as resp:
                if resp.status >= 200 and resp.status <= 399:
                    # data = resp.json()
                    data = json.load(resp)
                    installed_models = [m.get("name")
                                        for m in data.get("models", [])]
                    console.print(
                        f"models - expected: {self.model_name}, "
                        f"installed: {installed_models}")
                    if (self.model_name is not None
                            and self.model_name.split("/")[-1]
                            not in installed_models):
                        raise LLMEngineHTTPError(
                            f"Model {self.model_name} not found.")
                    return True
                else:
                    raise LLMEngineHTTPError("Failed to connect to LLM."
                                             "LLM server responded with "
                                             f" status {resp.status}")
        except urllib.error.HTTPError as err:
            raise LLMEngineHTTPError(
                f"Ollama health check failed: "
                f"HTTP {err.code} from '{endpoint}'"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=self.api_base,
                    data={
                        "timeout_seconds": self.timeout_seconds,
                        "http_status": err.code,
                    }
                )
            ) from err
        except urllib.error.URLError as err:
            raise LLMEngineConnectionError(
                f"Ollama server is unreachable at '{endpoint}'"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=self.api_base,
                    data={
                        "timeout_seconds": self.timeout_seconds,
                    }
                )
            ) from err
        except (TimeoutError, OSError, http.client.HTTPException) as err:
            raise LLMEngineHealthCheckError(
                f"Ollama health check timed out for '{endpoint}':"
                f"{repr(err)} : {err.__cause__}",
                errcontext=ErrorContext(
                    source=self.api_base,
                    data={
                        "timeout_seconds": self.timeout_seconds,
                        "error_type": type(err).__name__,
                    }
                )
            ) from err

    @contextmanager
    def managed_ollama_server(
        self,
        startup_timeout: float = 15.0
    ) -> Generator[None, None, None]:
        """
        Context manager to spin up 'ollama serve' if not already running.
        - shutdown_on_exit: If True, terminates the server on exit (only if
                            we started it).
                            If False, leaves it running in the background.
        """
        # already_running = self.check_health()
        server_process: subprocess.Popen | None = None
        try:
            console.print("[bold blue] Starting Ollama [/bold blue]")
            try:
                self.check_health()
                logger.info("Ollama server is already running externally. "
                            "Skipping startup.")
            except LLMEngineConnectionError:
                logger.info("Starting Ollama server programmatically...")
                server_process = subprocess.Popen(
                    ["ollama", "serve"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                # Poll until healthy
                start_time = time.monotonic()
                while True:
                    try:
                        self.check_health()
                        break
                    except LLMEngineConnectionError:
                        if time.monotonic() - start_time > startup_timeout:
                            # if server_process:
                            #     server_process.terminate()
                            raise TimeoutError(
                                "Ollama server failed to start within "
                                "the timeout period."
                                )
                        # Detect a process that exited before becoming healthy.
                        if server_process.poll() is not None:
                            raise RuntimeError(
                                "Ollama server process exited during startup."
                            )
                        time.sleep(0.5)
                    logger.info("Ollama server is up and healthy!")
            yield
        finally:
            # Only shut down if *we* started
            # (it wont close if started somewhere else)
            console.print("[bold blue] Ending Ollama [/bold blue]")
            if server_process is not None:
                logger.info("Shutting down Ollama server for "
                            "this procedure...")
                server_process.terminate()
                try:
                    server_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    logger.warning("Ollama server didn't terminate "
                                   "gracefully, forcing kill...")
                    server_process.kill()
                    server_process.wait()
                logger.info("Ollama server stopped successfully.")
            elif server_process is None:
                logger.info("Procedure complete. Leaving Ollama server "
                            "running in the background.")
