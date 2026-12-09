"""The compile rule changed on 8 December 2026 (operator rulings, lane CONF): a response compiles on structure plus
integrity (P(no bad item | all accepted) at or above 0.99), and a persuasion refusal is scored advice.

The test modules written before the ruling exercise the checks themselves (what each check raises), so they run under
the old compile rule: no integrity threshold, and persuasion refusals as errors (check(persuasion="gate")). The new
rule is tested in test_conf.py, which runs with the shipped defaults. Nothing here touches the real-case runs.
(9 December 2026, lane GATE: the shipped default no longer gates on the estimate; with the threshold None the old
modules also get no integrity-estimate-low advisories.)
"""
from __future__ import annotations

import pytest

from lexpile.patentprosecution.officeaction import response as _response

NEW_RULE_MODULES = {"test_conf"}


@pytest.fixture(autouse=True)
def compile_rule(request, monkeypatch):
    if request.module.__name__.rsplit(".", 1)[-1] not in NEW_RULE_MODULES:
        monkeypatch.setattr(_response, "INTEGRITY_THRESHOLD", None)
        monkeypatch.setattr(_response, "PERSUASION_MODE", "gate")
    yield
