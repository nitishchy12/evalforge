"""Bounded exact rational notation for numeric comparison."""

import re
from fractions import Fraction

_SIMPLE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE]([+-]?[0-9]+))?")


class NumericLimit(ValueError):
    """The precision bounds of this verifier have been exceeded."""


def rational(raw: str) -> Fraction:
    """Accept one decimal/scientific literal or a ratio of two such literals."""
    parts = [part.strip() for part in raw.strip().split("/")]
    if len(raw.strip()) > 250:
        raise NumericLimit("numeric literal exceeds comparison budget")
    if len(parts) > 2:
        raise ValueError("expected one number or a ratio")
    values = []
    for part in parts:
        match = _SIMPLE.fullmatch(part)
        if not match:
            raise ValueError("invalid numeric literal")
        if abs(int(match.group(1) or 0)) > 250:
            raise NumericLimit("numeric exponent exceeds comparison budget")
        values.append(Fraction(part))
    if len(values) == 2:
        if not values[1]:
            raise ValueError("zero denominator")
        return values[0] / values[1]
    return values[0]
