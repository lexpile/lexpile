"""Build a guard question exactly as the library does, without a full response: the library's own
Response._guard (response.py) is called with a stand-in for `self` that has the library's own Response._whose and an
_ask that records the Question instead of asking a judge. So the sentence, the "THE DOCUMENTS IT RESTS ON" list with
each premise's owner (guard.4), the rubric (GUARD_RUBRIC) and the empty statement are the library's. A sentence the
library's code stops before the judge (the word "interview": _INTERVIEW) yields no question (returned as None).
Premise specs (mechanics): ("spec", where, quote) the applicant's specification; ("ref", ref_id, where, quote) a
reference of the matter; ("claim", n, letter) a claim element; ("action", text) an Office Action statement.
"""
from patents import Matter, Teaches, Recites, Inference  # noqa: F401
from patents import judge as J
from patents.model import ExaminerSays
from patents.response import Response, GUARD_RUBRIC


class _Stand:
    _whose = staticmethod(Response._whose)

    def __init__(self):
        self.asked = []

    def _ask(self, kind, statement, shown, rubric=(), label="", images=()):
        self.asked.append(J.Question(kind, statement, shown, tuple(rubric), label, images=tuple(images or ())))
        return None, None


def premise(m: Matter, spec):
    t = spec[0]
    if t == "spec":
        return Teaches(m.spec.cite(spec[2], spec[1]))
    if t == "ref":
        return Teaches(m.references[spec[1]].cite(spec[3], spec[2]))
    if t == "claim":
        return Recites(m.claims[spec[1]].element(spec[2]))
    if t == "action":
        return ExaminerSays(spec[1])
    raise ValueError(f"unknown premise spec {spec!r}")


def guard_question(m: Matter, sentence: str, premises_spec, label: str):
    """The Question the library would put to the guard for this sentence and premises, or None if code stops it."""
    s = _Stand()
    out = []
    Response._guard(s, sentence, label, None, out, [], [premise(m, p) for p in premises_spec])
    if out or not s.asked:
        return None
    q = s.asked[-1]
    assert q.kind == "guard" and q.statement == "" and tuple(q.rubric) == tuple(GUARD_RUBRIC)
    return q
