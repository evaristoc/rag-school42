from abc import ABC, abstractmethod


class IHealthChecker(ABC):
    """Protocol contract for health checking components."""
    @abstractmethod
    def check_health(self) -> bool:
        pass
