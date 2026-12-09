"""Put the frozen items to one model as the library's judge (adapters.claude_judge, prefetch), and keep every raw
answer. One cache file per (model, run): verdicts/<model>.<run>.json.
Copied from judge_expand2/scripts/run_judge.py; changes for the guard set: the question carries its rubric
(GUARD_RUBRIC, stored in ITEMS.json) as the library asks it; Sonnet only, run main only, recheck switch off (the
default claude_judge); one process, 4 workers (the adapter's own semaphore is 4, so at most 4 children).

    PYTHONPATH=snap/src python -B scripts/run_judge.py --model claude-sonnet-5-5 --run main

Children: --workers per process (default 4). A call that raises is never cached; failed questions get one more pass at the end.
Stops (exit 3) if more than 5% of calls so far have failed, checked after every chunk of 12 questions once
at least 24 calls are made.
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from patents import judge as J, adapters as A  # noqa: E402

MODELS = ("claude-sonnet-5-5",)  # Sonnet alone (operator: "okay, so sonnet alone"); no Opus, no Fable, no Haiku

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True, choices=MODELS)
ap.add_argument("--run", required=True, choices=("main",))
ap.add_argument("--workers", type=int, default=4)
args = ap.parse_args()

items_path = ROOT / "ITEMS.json"
items_sha = hashlib.sha256(items_path.read_bytes()).hexdigest()
items = json.loads(items_path.read_text(encoding="utf-8"))["items"]
if args.run == "repeat":
    items = [x for x in items if x["repeat"]]
tag = f"{args.model}.{args.run}"
for d in ("verdicts", "raw", "calls"):
    (ROOT / d).mkdir(exist_ok=True)
raw_path, calls_path = ROOT / "raw" / f"{tag}.jsonl", ROOT / "calls" / f"{tag}.jsonl"

qs = {x["id"]: J.Question(x["question"]["kind"], x["question"]["statement"], x["question"]["shown"],
                          tuple(x["question"]["rubric"]), x["question"]["label"]) for x in items}
by_prompt = {hashlib.sha256(A.judge_prompt(q).encode()).hexdigest(): i for i, q in qs.items()}
lock = threading.Lock()
RETRY_MARK = "\n\nYOUR PREVIOUS ANSWER COULD NOT BE USED:"


def recording_runner(argv, stdin, timeout):
    t0 = time.time()
    res = A.cli_runner(argv, stdin, timeout)
    base = stdin.split(RETRY_MARK)[0]
    env = None
    try:
        env = json.loads(res.stdout)
    except ValueError:
        pass
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "secs": round(time.time() - t0, 1),
           "item": by_prompt.get(hashlib.sha256(base.encode()).hexdigest()), "retry_prompt": RETRY_MARK in stdin,
           "argv_flags": [a for a in argv[1:] if a != argv[argv.index("--system-prompt") + 1]],
           "system_sha256": hashlib.sha256(argv[argv.index("--system-prompt") + 1].encode()).hexdigest(),
           "stdin_sha256": hashlib.sha256(stdin.encode()).hexdigest(), "rc": res.returncode,
           "timed_out": res.timed_out, "apiKeySource": (env or {}).get("apiKeySource") if isinstance(env, dict) else None,
           "stdout": res.stdout, "stderr": res.stderr[-2000:]}
    with lock, raw_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return res


# subscription evidence: what the child environment would carry (names only, never values)
child = A.child_env()
leaks = sorted(k for k in child if any(s in k.upper() for s in ("API_KEY", "AUTH_TOKEN", "BEDROCK", "VERTEX", "FOUNDRY",
                                                                  "BASE_URL")))
parent_named = sorted(k for k in os.environ if "ANTHROPIC" in k.upper() or k.upper().endswith("_API_KEY"))
judge = A.claude_judge(args.model, runner=recording_runner)  # recheck off (default)
assert not getattr(judge, "recheck", False) and judge.prompt_version == A.JUDGE_PROMPT
cache = ROOT / "verdicts" / f"{tag}.json"
J.use_judge(judge, cache=cache, strict=False)  # name unset: the key carries "<model> adapt-judge/0.5" (judge_identity)
keys = {i: q.key() for i, q in qs.items()}
errors = {}
todo = [i for i in qs if keys[i] not in J.config.cache]
print(f"{tag}: {len(qs)} items, {len(todo)} to ask; child env key-like names: {leaks}", flush=True)


def calls_so_far():
    return len(A.CALLS), sum(1 for c in A.CALLS if "error" in c)


stopped = False
for pass_no in (1, 2):
    todo = [i for i in qs if keys[i] not in J.config.cache]
    for s in range(0, len(todo), 12):
        chunk = todo[s:s + 12]
        out = A.prefetch([qs[i] for i in chunk], judge, workers=args.workers)
        for i in chunk:
            v = out.get(keys[i])
            if isinstance(v, Exception):
                errors.setdefault(i, []).append(f"pass {pass_no}: {type(v).__name__}: {str(v)[:300]}")
        n, bad = calls_so_far()
        print(f"  pass {pass_no} {s + len(chunk)}/{len(todo)} calls {n} failed {bad}", flush=True)
        if n >= 24 and bad > 0.05 * n:
            stopped = True
            break
    if stopped:
        break

with calls_path.open("w", encoding="utf-8") as f:
    for c in A.CALLS:
        f.write(json.dumps(c) + "\n")
n, bad = calls_so_far()
summary = {"tag": tag, "items_sha256": items_sha, "items": len(qs), "answered": sum(keys[i] in J.config.cache for i in qs),
           "calls": n, "failed_calls": bad, "retried_verdicts": sum("(retried)" in J.config.cache[keys[i]]["by"]
                                                                  for i in qs if keys[i] in J.config.cache),
           "unanswered": {i: errors.get(i) for i in qs if keys[i] not in J.config.cache}, "errors": errors,
           "stopped_at_5pct": stopped, "child_env_key_like_names": leaks, "parent_env_anthropic_names": parent_named,
           "keys": keys, "judge_identity": J.judge_identity(judge)}
(ROOT / "calls" / f"{tag}.summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in summary.items() if k not in ("keys", "errors")}, indent=1))
sys.exit(3 if stopped else 0)
