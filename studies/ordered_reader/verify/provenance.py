"""Print the call provenance of study A from the archived records (after unzipping answers.zip).

    python -B verify/provenance.py

For each stage: requested model and effort as recorded, the command in the released runner, calls in the
reservation ledger, distinct Codex threads, any model field the provider reported in the event logs, call
times, and the SHA-256 of every prompt as sent (CRLF in the saved prompt files turned back into LF).
No model calls, no network, writes nothing.
"""
from datetime import datetime, timezone
import hashlib
import json
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
RUN = STUDY / "reader-pilot-run"
sys.path.insert(0, str(STUDY))
import run_reader_annotations as codex  # noqa: E402

STAGES = {
    "annotation (two passes + reconciliation)": (RUN, RUN / "annotation-manifest.json"),
    "baseline reader arm": (RUN / "reader-arm", RUN / "reader-arm" / "freeze.json"),
    "ordered reader arm": (RUN / "ordered-reader-arm", RUN / "ordered-reader-arm" / "freeze.json"),
    "paired semantic scoring": (RUN / "paired-scoring", RUN / "paired-scoring" / "freeze.json"),
}


def utc(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec="seconds")


def main():
    print("command in run_reader_annotations.py:", " ".join(codex.COMMAND))
    for stage, (folder, record) in STAGES.items():
        meta = json.loads(record.read_text(encoding="utf-8"))
        calls = [json.loads(x) for x in (folder / "calls.jsonl").read_text(encoding="utf-8").splitlines()]
        threads, reported, times = set(), set(), []
        prompts = {}
        for call in calls:
            name = call["call"]
            for line in (folder / f"{name}.events.jsonl").read_text(encoding="utf-8").splitlines():
                event = json.loads(line)
                if event["type"] == "thread.started":
                    threads.add(event["thread_id"])
                    times.append(int(event["thread_id"].replace("-", "")[:12], 16) / 1000)
                for key in ("model", "model_slug", "model_id"):
                    if key in event or key in event.get("item", {}):
                        reported.add(str(event.get(key) or event["item"].get(key)))
            prompts[name] = hashlib.sha256((folder / f"{name}.prompt.txt").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        print(f"\n## {stage}")
        print(f"  recorded model: {meta.get('model')}; recorded effort: {meta.get('reasoning_effort', meta.get('effort'))}; "
              f"cap: {meta.get('annotation_call_cap', meta.get('call_cap', meta.get('cap')))}")
        print(f"  ledger calls: {len(calls)}; ledger models: {sorted({c['model'] for c in calls})}; distinct threads: {len(threads)}")
        print(f"  provider-reported model in events: {sorted(reported) or 'none'}")
        print(f"  reserved {utc(min(c['reserved_at'] for c in calls))} to {utc(max(c['reserved_at'] for c in calls))}; "
              f"thread starts {utc(min(times))} to {utc(max(times))}")
        for name, digest in prompts.items():
            print(f"  prompt {name}: {digest}")


if __name__ == "__main__":
    main()
