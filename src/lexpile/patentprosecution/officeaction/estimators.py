"""Estimators: functions that put a number on an argument or a claim.

Two kinds are supported:

- ``acceptance``  how likely the examiner is to accept a given argument
- ``value``       what a claim is worth

There can be several estimators of each kind, as there are several ways to take
an average. Each one carries its ``Evidence``: the data or study that shows how
well it predicts. An estimator registered without evidence still runs, but every
number it returns is marked ``validated=False``, and tables show that mark.

No estimator ships with numbers of its own. ``base_rate`` does honest arithmetic
on counts you supply from your own data. Anything that calls a model must be
registered by you, with its evidence, because this package cannot vouch for it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Evidence:
    """What backs an estimator. Fill in what was actually measured."""

    source: str  # dataset or study, with enough detail to find it again
    n: int | None = None  # cases it was tested on
    period: str = ""  # dates the test cases cover
    metric: str = ""  # e.g. "Brier score", "AUC", "calibration within 5 points"
    result: str = ""  # the measured figure
    notes: str = ""  # known limits: leakage, selection, drift


@dataclass(frozen=True)
class Estimate:
    value: float
    low: float | None = None
    high: float | None = None
    estimator: str = ""
    validated: bool = False
    basis: str = ""

    def __str__(self):
        rng = f" [{self.low:.2f}–{self.high:.2f}]" if self.low is not None and self.high is not None else ""
        mark = "" if self.validated else " (unvalidated)"
        return f"{self.value:.2f}{rng}{mark}"


@dataclass
class Estimator:
    name: str
    kind: str  # acceptance | value
    fn: Callable
    evidence: Evidence | None = None
    uses_model: bool = False

    def __call__(self, *args, **kwargs) -> Estimate:
        out = self.fn(*args, **kwargs)
        if isinstance(out, Estimate):
            value, low, high, basis = out.value, out.low, out.high, out.basis
        elif isinstance(out, tuple):
            value, low, high = out
            basis = ""
        else:
            value, low, high, basis = float(out), None, None, ""
        return Estimate(value, low, high, self.name, self.evidence is not None, basis)


_registry: dict[str, Estimator] = {}


def register(name: str, kind: str, fn: Callable, *, evidence: Evidence | None = None,
             uses_model: bool = False) -> Estimator:
    if kind not in ("acceptance", "value"):
        raise ValueError("kind must be 'acceptance' or 'value'")
    est = Estimator(name, kind, fn, evidence, uses_model)
    _registry[name] = est
    return est


def estimators(kind: str | None = None) -> list[Estimator]:
    return [e for e in _registry.values() if kind is None or e.kind == kind]


def clear() -> None:
    _registry.clear()


def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """A proportion with its Wilson score interval (95% by default)."""
    if n <= 0:
        raise ValueError("n must be positive")
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return p, max(0.0, centre - half), min(1.0, centre + half)


def base_rate(counts: dict[str, tuple[int, int]], key: Callable[..., str]) -> Callable:
    """An acceptance estimator from counts you supply.

    ``counts`` maps a bucket (an examiner, an art unit, an argument type) to
    (times accepted, times tried). ``key`` picks the bucket for an attack.
    Different ``key`` functions give different, equally legitimate estimates.
    """
    def fn(response, rejection, argument) -> Estimate:
        bucket = key(response, rejection, argument)
        if bucket not in counts:
            raise KeyError(f"no counts for {bucket!r}")
        won, tried = counts[bucket]
        p, lo, hi = wilson(won, tried)
        return Estimate(p, lo, hi, basis=f"{won}/{tried} for {bucket}")
    return fn


def acceptance(response) -> dict[str, list[tuple[str, str, Estimate]]]:
    """Run every acceptance estimator over every attack in a response."""
    out: dict[str, list] = {}
    for est in estimators("acceptance"):
        rows = []
        for rej, arg in response.attacks:
            try:
                rows.append((rej.id, type(arg).__name__, est(response, rej, arg)))
            except KeyError:
                continue
        out[est.name] = rows
    return out


def value(response, claim: int) -> dict[str, Estimate]:
    """Run every value estimator on one claim as it stands after the response."""
    words = [e.text for e in response.elements(claim)]
    return {est.name: est(response.matter, claim, words) for est in estimators("value")}
