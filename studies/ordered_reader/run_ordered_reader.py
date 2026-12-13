"""Freeze and replay the ten pilot sections without live downstream judges."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import run_reader_annotations as codex

sys.path.insert(0, str(codex.ROOT / "src"))
from lexpile.patentprosecution.officeaction import adapters, judge
from lexpile.patentprosecution.officeaction.model import Matter
from lexpile.patentprosecution.officeaction.review import review
from lexpile.patentprosecution.officeaction.review_cli import read_reply
from ordered_reader import decode, ordered_prompt

ROOT = codex.RUN
BASE = ROOT / "reader-arm"
OUT = ROOT / "ordered-reader-arm"
SYSTEM = ("You convert an ordered patent reply into Lexpile items. Preserve the reply's "
          "mistakes, citations and wording. Return only the requested JSON array. Do not use tools.")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def invoke(section, prompt):
    try:
        return codex.invoke(section, prompt)
    except (OSError, ValueError, RuntimeError, IndexError) as error:
        (OUT / f"{section}.failure.txt").write_text(str(error), encoding="utf-8")
        return []


def report_pipeline(plans):
    def refuse(*args, **kwargs):
        return None  # Leave the question explicitly unjudged in an offline replay.
    results = {}
    for case in codex.CASES:
        path = codex.ROOT / "examples" / f"real_{case}"
        matter = Matter.from_json(path / "matter.json")
        reply = read_reply(str(path / "record" / "reply-rem-3.txt"))
        for arm in ("baseline", "ordered"):
            index = 0
            def reader(prompt):
                nonlocal index
                index += 1
                key = f"{case}-section-{index}"
                if prompt != plans[key][0]:
                    raise ValueError(f"Pipeline prompt changed at {key}")
                path = BASE / f"{key}.labels.json" if arm == "baseline" else OUT / f"{key}.items.json"
                payload = read_json(path)
                return adapters.parse_items(json.dumps(payload), allow_empty=True)
            judge.use_judge(refuse, strict=False)
            judge.use_record(matter.record)
            try:
                response = review(reply, matter, reader, name=case)
                results[f"{case}-{arm}"] = {"sections": index, "report": response.report()}
            except (ValueError, TypeError, KeyError, RuntimeError, AttributeError, IndexError) as error:
                results[f"{case}-{arm}"] = {"sections": index, "error": str(error)}
    (OUT / "pipeline.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


def main():
    baseline = read_json(BASE / "freeze.json")
    stem = adapters.READER_SYSTEM + "\n\n"
    plans = {}
    for key, digest in baseline["prompts"].items():
        full = (BASE / f"{key}.prompt.txt").read_text(encoding="utf-8")
        if not full.startswith(stem):
            raise ValueError(f"Baseline system mismatch in {key}")
        prompt = full[len(stem):]
        if sha(prompt.encode()) != digest:
            raise ValueError(f"Baseline prompt hash mismatch in {key}")
        units, request = ordered_prompt(prompt)
        plans[key] = prompt, units, SYSTEM + "\n\n" + request
    assert len(plans) == 10
    labels = {case: sha((ROOT / f"{case}-reference.labels.json").read_bytes()) for case in codex.CASES}
    assert labels == baseline["reference_sha256"]
    if sys.argv[1:] == ['--replay-only']:
        report_pipeline(plans)
        return
    OUT.mkdir(exist_ok=False)
    freeze = {"reference_sha256": labels, "model": codex.MODEL, "effort": "medium", "call_cap": len(plans),
              "prompt_sha256": {key: sha(request.encode()) for key, (_, _, request) in plans.items()},
              "files": {name: sha((codex.LANE / name).read_bytes()) for name in
                        ("PLAN-ORDERED-READER.md", "ordered_reader.py", "run_ordered_reader.py")}}
    (OUT / "freeze.json").write_text(json.dumps(freeze, indent=2), encoding="utf-8")
    codex.RUN = OUT
    summary = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        work = {key: pool.submit(invoke, key, request) for key, (_, _, request) in plans.items()}
        for key, (_, units, _) in plans.items():
            rows = work[key].result()
            items, audit = decode(units, rows)
            (OUT / f"{key}.items.json").write_text(json.dumps(items if not audit["issues"] else [], ensure_ascii=False, indent=2), encoding="utf-8")
            summary[key] = audit
    (OUT / "coverage.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    report_pipeline(plans)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()



