"""Runnable adapter features in this release. Model/service availability is separate."""

from collections.abc import Iterable
from types import MappingProxyType

_WIRE = frozenset(
    {"text", "system_instruction", "temperature_parameter", "token_limit", "usage_if_returned"}
)
CAPABILITIES = MappingProxyType(
    {
        "fixture": frozenset({"text", "offline_replay"}),
        "openai": _WIRE,
        "anthropic": _WIRE,
        "gemini": _WIRE,
        "local": _WIRE | {"loopback_endpoint"},
    }
)


def require(provider: str, features: Iterable[str]) -> None:
    """Validate the requested operation before dispatch; unknown features fail closed."""
    if provider not in CAPABILITIES:
        raise ValueError("Unknown provider adapter")
    if isinstance(features, str):
        raise TypeError("Pass a collection of feature names")
    if set(features) - CAPABILITIES[provider]:
        raise ValueError("Unsupported adapter capability")
