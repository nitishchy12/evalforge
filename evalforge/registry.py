"""Explicit registration of trusted, in-process evaluator functions."""

from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class EvaluatorRegistry[T]:
    """Dispatch a text response to its named scorer. Register trusted code at startup."""

    def __init__(self) -> None:
        self._scorers: dict[str, Callable[[str], T]] = {}

    def register(self, name: str, scorer: Callable[[str], T]) -> None:
        if not name.strip() or name in self._scorers:
            raise ValueError("Evaluator name must be nonempty and unique")
        self._scorers[name] = scorer

    def grade(self, name: str, response: str) -> T:
        """Compute a grade or propagate the evaluator error to the caller."""
        return self._scorers[name](response)
