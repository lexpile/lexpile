"""Run a drafted response program on a real case, from its verdict cache. No model is called.

    python examples/drafted_run.py 19082775
    python examples/drafted_run.py 19658292
    python examples/drafted_run.py 18449618      (also 18695072, 18646573, 18746849, 18792139)

The programs (examples/drafted_<case>_response.py) were written by a fresh drafting session: a language
model given the package, its README and the file wrapper, with no access to earlier work on the case. The
judge's verdicts from the drafter's own live run are cached in examples/real_<case>/drafted/verdicts.json.
This script installs a judge that reads that cache and nothing else: a question that is not in the cache is
reported as not judged, and the cache is never written back.

Writes, under examples/real_<case>/drafted/out/, for each strategy that compiles at draft level:
    <strategy>.report.txt     the report (structure, integrity, persuasion advice, confidence)
    <strategy>.prose.txt      the response as text (template prose: plain, correct by construction)
    <strategy>.lexpile.json   the compiled Lexpile document
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import real_run as rr  # noqa: E402

from lexpile.patentprosecution.officeaction import lenient, prose, use_judge, use_record  # noqa: E402
from lexpile.patentprosecution.officeaction import adapters as ad  # noqa: E402
from lexpile.patentprosecution.officeaction import judge as J  # noqa: E402

CASES = ("19082775", "19658292", "18449618", "18695072", "18646573", "18746849", "18792139")
SONNET, OPUS = "claude-sonnet-5-5", "claude-opus-5-5"
MISSES: list = []


def _no_call(*a, **k):
    raise RuntimeError("drafted_run: a model call was attempted (question not in the cache)")


ad.cli_runner = _no_call
ad.call = _no_call


def _miss_as_not_judged():
    """Keep the installed judge's identity (the cache keys depend on it) but answer a question that is not in
    the cache with None, so it is reported as not judged."""
    j = J.config.judge
    takes = J._takes_lookup(j)

    def two(q, lookup=None):
        MISSES.append((q.kind, q.label))
        return None

    def one(q):
        MISSES.append((q.kind, q.label))
        return None
    w = two if takes else one
    w.__dict__.update(getattr(j, "__dict__", {}))
    for a in ("model", "prompt_version", "judges", "models", "rule", "routes", "effort", "system_sha256",
              "sees_images", "figure_identity", "figure_judge", "recheck"):
        if hasattr(j, a) and not hasattr(w, a):
            setattr(w, a, getattr(j, a))
    J.config.judge = w


def _install(case: str):
    cache = HERE / f"real_{case}" / "drafted" / "verdicts.json"
    use_record(None)  # the drafters' live runs offered the judge no record look-ups
    if case == "19082775":
        # the identity the drafter's live run used: single Sonnet, doubtful items to a Sonnet + Opus panel
        name = f"drafter: {SONNET} (doubtful items: panel {SONNET} + {OPUS}) {ad.JUDGE_PROMPT}"

        def cache_only(q, lookup=None):
            raise RuntimeError("cache miss")
        cache_only.sees_images = True
        cache_only.figure_identity = f"{' + '.join(ad.FIGURE_MODELS)} {ad.FIGURE_PROMPT}"
        use_judge(cache_only, name=name, cache=cache, strict=False)
    else:
        judge, name, _ = rr.judge_setup(case, panel=False, figures=True)
        use_judge(judge, cache=cache, name=name, strict=False)
    J.config.cache_path = None  # read only
    _miss_as_not_judged()


def run(case: str) -> int:
    _install(case)
    with lenient():
        mod = importlib.import_module(f"drafted_{case}_response")
    if hasattr(mod, "strategies"):
        responses = {s.__name__: mod.m.respond(s) for s in mod.strategies}
    else:
        responses = {"argue": mod.r}
    out = HERE / f"real_{case}" / "drafted" / "out"
    out.mkdir(parents=True, exist_ok=True)
    compiled = 0
    for name, r in responses.items():
        rep = r.check("draft")
        integ = (rep.confidence.get("response") or {}).get("integrity") or {}
        ok = not rep.errors
        compiled += ok
        print(f"{case} {name}: {'compiles' if ok else 'DOES NOT COMPILE'} at draft; integrity "
              f"{integ.get('all_correct')} over {integ.get('judgments')} cached judgment(s); "
              f"errors {sorted({i.code for i in rep.errors})}")
        (out / f"{name}.report.txt").write_text(str(rep), encoding="utf-8")
        if ok:
            (out / f"{name}.prose.txt").write_text(prose(r), encoding="utf-8")
            (out / f"{name}.lexpile.json").write_text(json.dumps(r.compile(), indent=1, ensure_ascii=False,
                                                                 default=str), encoding="utf-8")
    kinds: dict = {}
    for kind, _label in set(MISSES):
        kinds[kind] = kinds.get(kind, 0) + 1
    print(f"{compiled} of {len(responses)} compile; {len(set(MISSES))} distinct question(s) were not in the cache "
          f"(not judged), by kind: {dict(sorted(kinds.items()))}; 0 model calls")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CASES:
        sys.exit(__doc__)
    sys.exit(run(sys.argv[1]))
