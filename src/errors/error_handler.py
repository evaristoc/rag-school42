import logging
from typing import Union, Optional, Callable
from src.config.console import console
from src.errors.domain_errors import AppError


class ErrorHandler:
    _logger = logging.getLogger("rag_pipeline")

    @classmethod
    def handle(cls,
               error: Union[AppError | Exception],
               *,
               fatal: bool = True,
               show_traceback: bool = False,
               action: Optional[Callable[[], None]] = None,
               ) -> None:
        """Centralized exception handler for logging and program exit control.
                :param error: The caught exception
                (AppError or generic Exception).
                :param fatal: If True, logs as ERROR and terminates process
                (SystemExit). If False, logs as WARNING and allows execution
                to proceed.
                :param show_traceback: If True,
                appends full stack trace to the log.
        """
        # if not any(ancestor.__name__ == 'AppError'
        #            for ancestor in error.__class__.__mro__):
        if not isinstance(error, AppError):
            console.print("[bold red]An non-domain error was found."
                          "We are about to close the app. Check the logs. "
                          "Goodbye.[/bold red]")
            console.print(f"{repr(error)} - {error.__cause__}")
            cls._logger.exception(error)
            raise SystemExit(1)
        else:
            errcontext_data = error.errcontext
            stage = errcontext_data.get("stage", "unknown")
            operation = errcontext_data.get("operation", "unknown")
            source = errcontext_data.get("source", "N/A")
            file_name = errcontext_data.get("file_name", "not_given")
            class_name = errcontext_data.get("class_name", "not_given")
            function_name = errcontext_data.get("function_name", "not_given")
            data = errcontext_data.get("data", "[]")

            log_msg = (
                f"[{error.__class__.__name__}] "
                f"Stage: '{stage}' | "
                f"Op: '{operation}' | "
                f"Source: '{source}' | "
                f"filename: '{file_name}' |"
                f"classname: '{class_name}' | "
                f"function_name: '{function_name}' | "
                f"Message: {error}"
                f"| data: {data}"
            )
            if action is not None:
                action()
            if fatal:
                console.print("[bold red]A fatal error was found."
                              "We are about to close the app. Check the logs."
                              "Goodbye.[/bold red]")
                cls._logger.exception(error)
                cls._logger.critical(
                    log_msg,
                    exc_info=False,
                    extra={"errcontext": errcontext_data}
                )
                raise SystemExit(1)
            else:
                console.print("[bold yellow]A warning error was found. "
                              "Time to check the logs.[/bold yellow]")
                cls._logger.error(
                    log_msg,
                    exc_info=show_traceback,
                    extra={"errcontext": errcontext_data}
                )

    @classmethod
    def reset(cls) -> None:
        """Resets log between pytest runs."""
        # cls._logger.clear()
        ...
