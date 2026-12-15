import functools
import inspect
import logging
import os
from typing import Callable, Any, Optional, TypeVar, ParamSpec
from src.errors.base_errors import ErrorContext, AppError
from src.errors.domain_errors import AppUnhandledException

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])
P = ParamSpec("P")
R = TypeVar("R")


# # When using decorators, if I call a function that is
# # decorated, that call will trigger the decorator FIRST.
# # The decorating function then will call the decorated
# # function and return a - modified - result from it.
# #
# # This level (eg. "error_contextualizer") is only required
# # if I need to pass arguments to the DECORATOR; otherwise,
# # it can be ommitted, my wrapper is ok with arguments for
# # the decorated function as long as they are passed as
# # *args, **kargs.
def error_contextualizer(
    operation: str,
    stage: str,
    custom_exception: Optional[Callable[..., Exception]] = None,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Decorator that automatically injects ErrorContext metadata (stage,
    operation, class, function, and file name) and merges with any existing
    inner error context.
    https://dev.to/erikwhiting88/implementing-the-decorator-pattern-in-python-1fdm
    https://www.geeksforgeeks.org/system-design/decorator-pattern/
    https://www.w3schools.com/python/python_decorators.asp
    """
    # decoration: if call my func, return the wrapper
    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        """@functools.wraps(xxx) is not needed unless I want
        # to preserve the metadata of the decorated function,
        # as it is the case for my project
        """
        @functools.wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            class_name = None
            ekeys = ["stage",
                     "operation",
                     "function_name",
                     "class_name",
                     "file_name",
                     "data",
                     "source"]
            if args and hasattr(args[0], "__class__")\
                    and not inspect.ismodule(args[0]):
                class_name = args[0].__class__.__name__
            func_name = func.__name__
            file_name = None
            try:
                file_path = inspect.getfile(func)
                file_name = os.path.basename(file_path)
            except (TypeError, OSError):
                pass
            try:
                return func(*args, **kwargs)
            except Exception as err:
                basic_errcontext = ErrorContext(
                    stage=stage,
                    operation=operation,
                    function_name=func_name,
                    class_name=class_name if class_name is not None else "",
                    file_name=file_name if file_name is not None else "",
                    source='',
                    data={}
                )
                # ---------------------------------------------------------
                # Existing AppError:
                #
                # Preserve the original error and its existing context.
                # Only add information that is missing.
                # ---------------------------------------------------------
                if isinstance(err, AppError):
                    if getattr(err, "errcontext", None) is None:
                        err.errcontext = basic_errcontext
                        raise
                    if isinstance(err.errcontext, dict):
                        # things that are already defined
                        myks = []
                        for k in err.errcontext:
                            if k in ekeys:
                                myks.append(k)
                        # now just add the missing ones
                        for neededk in ekeys:
                            if neededk not in myks:
                                if neededk == "stage":
                                    err.errcontext["stage"] = stage
                                elif neededk == "operation":
                                    err.errcontext["operation"] = operation
                                elif neededk == "function_name":
                                    err.errcontext["function_name"] = func_name
                                elif neededk == "class_name"\
                                        and class_name is not None:
                                    err.errcontext["class_name"] = class_name
                                elif neededk == "file_name"\
                                        and file_name is not None:
                                    err.errcontext["file_name"] = file_name
                                elif neededk == "source":
                                    err.errcontext["source"] = ''
                                elif neededk == "data":
                                    err.errcontext["data"] = {}
                        raise
                # ---------------------------------------------------------
                # Non-AppError:
                #
                # Translate it into the configured application exception.
                # The original exception is preserved as __cause__.
                # ---------------------------------------------------------
                error_message = (
                    f"Failure during {operation}: {repr(err)}"
                )
                if custom_exception:
                    raise custom_exception(
                        error_message,
                        errcontext=basic_errcontext,
                    ) from err
                # No specific application exception was configured.
                # Treat it as an unexpected/unhandled application error.
                else:
                    raise AppUnhandledException(
                        error_message,
                        errcontext=basic_errcontext,
                    ) from err
        return wrapper
    return decorator
