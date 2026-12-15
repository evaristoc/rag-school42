import sys
import logging
import fire  # # type: ignore[import-untyped]
from config.setup import setup  # # type: ignore[import-untyped]
from .application.cli import AppCLI

logger = logging.getLogger(__name__)


ALLOWED_OPTIONS = {
    "answer_dataset": {
        "--student_search_results_path",
        "--save_directory",
    },
    "answer": {
        "--k",
    },
    "search": {
        "--k",
    },
    "search_dataset": {
        "--save_directory",
        "--k",
        "--dataset_path",
    },
    "evaluate": {
        "--student_search_results_path",
        "--dataset_path",
    },
}


def validate_cli_arguments(argv: list[str]) -> None:
    if len(argv) < 2:
        return
    command = argv[1]
    allowed = ALLOWED_OPTIONS.get(command)
    if allowed is None:
        return
    if command in {"search", "answer"}:
        if len(argv) < 3:
            logger.critical(f"Command {command!r} requires "
                            "a question argument.")
            raise SystemExit(1)
        question = argv[2]
        print(f"This is your question: {question}")
        flag_args = flag_args = argv[3:]
    else:
        flag_args = flag_args = argv[2:]
    expecting_value = False
    for arg in flag_args:
        if expecting_value:
            expecting_value = False
            continue
        if arg and not arg.startswith("--"):
            logger.critical(f"Incorrect argument setup: {arg}")
            raise SystemExit(1)
        option = arg.split(" ", 1)[0]
        if option not in allowed:
            logger.critical(f"Unknown or malformed option {arg!r} "
                            f"for command {command!r}.")
            raise SystemExit(1)
        expecting_value = True
    if expecting_value:
        logger.critical("Missing value for the final flag option "
                        f"in command {command!r}.")
        raise SystemExit(1)


if __name__ == "__main__":
    validate_cli_arguments(sys.argv)
    setup()
    fire.Fire(AppCLI)
