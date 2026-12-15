from abc import ABC
from typing import Optional
from src.infrastructure.pipeline.pipelinemanager import PipelineManager


class PipelineRunner(ABC):
    """Base application runner.

    Provides un-decorated raw validation methods for input
    and output directories; concrete subclasses override
    and wrap them with `@error_contextualizer`
    to inject use-case telemetry.
    """

    def __init__(self) -> None:
        self._manager: Optional[PipelineManager] = None

    @property
    def manager(self) -> Optional[PipelineManager]:
        """Gets the pipeline/retrieval manager assigned to this runner."""
        return self._manager

    @manager.setter
    def manager(self, value: PipelineManager) -> None:
        """Allows assigning or swapping the manager after initialization."""
        self._manager = value
