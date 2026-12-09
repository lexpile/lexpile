"""Put several strategies side by side."""
from __future__ import annotations

from . import estimators as _est
from .facts import Asserted, NoRationale
from .response import Response


def compare(responses: list[Response], options: bool = False) -> list[dict]:
    """One row per strategy. ``options=True`` adds a row for every pull-up the action makes available."""
    responses = list(responses)
    if options and responses:
        names = {r.name for r in responses}
        responses += [o for o in responses[0].matter.pull_up_options() if o.name not in names]
    rows = []
    for r in responses:
        rep = r.check()
        facts = {id(f) for _, a in r.attacks for f in a.facts()}
        unsourced = sum(isinstance(a, NoRationale) for _, a in r.attacks) + sum(
            isinstance(f, Asserted) for _, a in r.attacks for f in a.facts())
        allowable = r.matter.allowable()
        pulled = sorted(a.incorporate for a in r.amendments if a.incorporate in allowable)
        whole = rep.confidence.get("response", {})
        row = {
            "strategy": r.name,
            "compiles": "yes" if rep.ok else "NO",
            "overcome": f"{sum(s.overcome for s in rep.standing)}/{len(rep.standing)}",
            "amendments": len(r.amendments),
            "attacks": len(r.attacks),
            "facts": len(facts),
            "unsourced": unsourced,
            "errors": len(rep.errors),
            "warnings": len(rep.warnings),
        }
        if allowable:
            row["allowable"] = ",".join(map(str, allowable))
            row["pulled up"] = ",".join(map(str, pulled)) or "-"
        split = rep.errors_by_figure()
        row["errors"] = f"{len(rep.errors)} (integrity {split['integrity']}, persuasion {split['persuasion']})"
        # lane CONF: the scores are weighed against each other, never multiplied together. Lane GATE (ruling 9 Dec
        # 2026): the integrity estimate is advisory unless check(enforce_estimate=True)
        g = rep.confidence.get("gate") or {}
        i = whole.get("integrity") or {}
        role = "enforced" if g.get("enforced") else "advisory"
        row["integrity (estimate)"] = (f"{i.get('all_correct', 1.0):.3f} vs {g['threshold']:g} ({role})"
                                       if g.get("threshold") is not None
                                       else f"{i.get('all_correct', 1.0):.3f} (no threshold)")
        ps = rep.scores.get("persuasiveness") or {}
        row["persuasiveness"] = (f"{ps['score']:.2f}" + (" judge only" if ps.get("label", "").endswith("no base rate set")
                                                         else "")) if ps.get("score") is not None else "-"
        row["robustness"] = "not estimated (deferred)"
        row["assertiveness"] = "not estimated (deferred)"
        for name, rows_ in _est.acceptance(r).items():
            if rows_:
                # The weakest link: a response is only as likely as its least likely argument.
                row[name] = str(min((e for _, _, e in rows_), key=lambda e: e.value))
        rows.append(row)
    return rows


def table(responses: list[Response], options: bool = False) -> str:
    rows = compare(responses, options)
    cols = list(dict.fromkeys(k for row in rows for k in row))
    widths = {c: max(len(c), *(len(str(r.get(c, ""))) for r in rows)) for c in cols}
    line = "  ".join(c.ljust(widths[c]) for c in cols)
    out = [line, "  ".join("-" * widths[c] for c in cols)]
    out += ["  ".join(str(r.get(c, "")).ljust(widths[c]) for c in cols) for r in rows]
    return "\n".join(out)
