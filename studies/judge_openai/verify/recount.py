"""Recount study B (GPT-6.2 Sol vs Sonnet 5.5 judge benchmark) from the released files.

Run after unzipping answers.zip in the study folder:

    python -B verify/recount.py

No model calls and no network; writes nothing. Uses the repository's src/ (judge prompt, parser, bound) and the
public Sonnet records in studies/judge_expand and studies/judge_expand2. Exit status 1 on any mismatch.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
REPO = STUDY.parents[1]
RUN = STUDY / "judge-openai-run"
sys.path.insert(0, str(STUDY))
import run_openai_judge as b  # noqa: E402  (inserts REPO/src on sys.path; main() is not called)
from lexpile.patentprosecution.officeaction import adapters, judge  # noqa: E402

CHECKS = []


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(name, recount, reported, source):
    CHECKS.append((name, recount, reported, source, recount == reported))


def item_bytes(study):
    # Same lookup as the runner: ITEMS.json in the study folder if present, else inside its answers.zip.
    folder = REPO / "studies" / study
    if (folder / "ITEMS.json").is_file():
        return (folder / "ITEMS.json").read_bytes()
    with zipfile.ZipFile(folder / "answers.zip") as archive:
        return archive.read("ITEMS.json")


def uuid7_time(value):
    return datetime.fromtimestamp(int(value.replace("-", "")[:12], 16) / 1000, timezone.utc)


def main():
    freeze = json.loads((RUN / "freeze.json").read_text(encoding="utf-8"))
    files = {"run_openai_judge.py": STUDY / "run_openai_judge.py", "PLAN-JUDGE-OPENAI.md": STUDY / "PLAN-JUDGE-OPENAI.md",
             "run_reader_annotations.py": STUDY / "run_reader_annotations.py",
             "adapters.py": REPO / "src/lexpile/patentprosecution/officeaction/adapters.py",
             "judge.py": REPO / "src/lexpile/patentprosecution/officeaction/judge.py"}
    for name, path in files.items():
        check(f"freeze sha256 {name} ({path.relative_to(REPO).as_posix()})", sha(path.read_bytes()), freeze["sha256"][name],
              "judge-openai-run/freeze.json")
    check("freeze system text sha256 (adapters.JUDGE_SYSTEM)", sha(adapters.JUDGE_SYSTEM.encode()), freeze["system_sha256"],
          "judge-openai-run/freeze.json")
    for study, digest in freeze["item_file_sha256"].items():
        check(f"freeze item file {study} ITEMS.json", sha(item_bytes(study)), digest,
              "judge-openai-run/freeze.json")
    check("freeze command equals released runner command", freeze["command"], b.codex.COMMAND, "run_reader_annotations.py")

    items = b.inputs()  # asserts item hashes, rendered prompts against the Sonnet stdin hashes, and 1,160 items
    attempts = [json.loads(line) for line in (RUN / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]
    check("attempt order equals the deterministic hash order", [a["id"] for a in attempts], [i["id"] for i in items],
          "judge-openai-run/attempts.jsonl")
    check("attempt prompt hashes equal regenerated prompts", [a["prompt_sha256"] for a in attempts],
          [sha(i["prompt"].encode()) for i in items], "judge-openai-run/attempts.jsonl")

    results = {row["id"]: row for row in map(json.loads, (RUN / "results.jsonl").read_text(encoding="utf-8").splitlines())}
    check("results rows", len(results), 1160, "REPORT.md; paper")
    check("parseable verdicts", sum(isinstance(r["ok"], bool) for r in results.values()), 1160, "REPORT.md")

    # Every per-call event log: one fresh thread, a completed turn, no tool use, and the parsed final message
    # equals the ledger verdict.
    threads, models, tool_events, mismatched, times = set(), Counter(), 0, [], []
    usage = Counter()
    stderr_variants = Counter()
    for item in items:
        events = [json.loads(x) for x in (RUN / f"{item['id']}.events.jsonl").read_text(encoding="utf-8").splitlines()]
        stderr_variants[sha((RUN / f"{item['id']}.stderr.txt").read_bytes())] += 1
        started = [e["thread_id"] for e in events if e["type"] == "thread.started"]
        threads.update(started)
        times.extend(uuid7_time(t) for t in started)
        for e in events:
            for key in ("model", "model_slug", "model_id"):
                if key in e or key in e.get("item", {}):
                    models[e.get(key) or e["item"].get(key)] += 1
            if e.get("item", {}).get("type") in {"command_execution", "mcp_tool_call", "web_search"}:
                tool_events += 1
            if e["type"] == "turn.completed":
                usage.update({k: v for k, v in e["usage"].items() if isinstance(v, int)})
        messages = [e["item"]["text"] for e in events if e["type"] == "item.completed" and e["item"].get("type") == "agent_message"]
        ok, reason = adapters.parse_verdict(messages[-1])
        row = results[item["id"]]
        if (ok, reason) != (row["ok"], row["reason"]) or not any(e["type"] == "turn.completed" for e in events):
            mismatched.append(item["id"])
    check("event logs whose parsed verdict differs from results.jsonl", mismatched, [], "events vs results.jsonl")
    check("distinct Codex threads (one per item)", len(threads), 1160, "PLAN (one fresh session per item)")
    check("tool-use events", tool_events, 0, "PLAN (tool-disabled)")
    print(f"provider-reported model fields in events: {dict(models) or 'none'}")
    print(f"thread start times (UUIDv7): {min(times).isoformat()} to {max(times).isoformat()}")
    print(f"stderr variants: {len(stderr_variants)}; token usage summed over turn.completed: {dict(usage)}")

    # Sonnet arm, independently of the 'sonnet' field in results.jsonl: the public verdict files.
    sonnet, sonnet_models, sonnet_reported, sonnet_times = {}, Counter(), Counter(), []
    for study in b.STUDIES:
        with zipfile.ZipFile(REPO / "studies" / study / "answers.zip") as archive:
            summary = json.loads(archive.read("calls/claude-sonnet-5-5.main.summary.json"))
            verdicts = json.loads(archive.read("verdicts/claude-sonnet-5-5.main.json"))
            for line in archive.read("raw/claude-sonnet-5-5.main.jsonl").splitlines():
                call = json.loads(line)
                flags = call["argv_flags"]
                flags = json.loads(flags.replace("'", '"')) if isinstance(flags, str) and flags.startswith("[") else flags
                if isinstance(flags, list) and "--model" in flags:
                    sonnet_models[flags[flags.index("--model") + 1]] += 1
                try:
                    sonnet_reported.update(json.loads(call["stdout"]).get("modelUsage", {}).keys())
                except (ValueError, TypeError):
                    sonnet_reported["(unparsed stdout)"] += 1
                sonnet_times.append(call["t"])
        for name, key in summary["keys"].items():
            sonnet[f"{study}-{name}"] = verdicts[key]["ok"]
    check("Sonnet verdicts found for every item", sorted(sonnet) == sorted(results), True, "studies/judge_expand*/answers.zip")
    check("Sonnet verdicts equal the 'sonnet' field in results.jsonl", [sonnet[i] for i in sorted(results)],
          [results[i]["sonnet"] for i in sorted(results)], "results.jsonl")
    print(f"Sonnet raw calls (all, incl. retries): requested --model {dict(sonnet_models)}; "
          f"reported modelUsage {dict(sonnet_reported)}; call times {min(sonnet_times)} to {max(sonnet_times)}")

    meta = {}
    for study in b.STUDIES:
        for it in json.loads(item_bytes(study))["items"]:
            meta[f"{study}-{it['id']}"] = it
    check("public applications in the 1,160 items", sorted({m["matter"] for m in meta.values()}),
          ["real_18411942", "real_19082775", "real_19658292"], "REPORT.md; paper ('three public applications')")

    expected = {("supports", "bad"): (2, 600, 1.05, 1), ("supports", "good"): (0, 200, 1.49, 1),
                ("absent", "bad"): (0, 300, 0.99, 0), ("absent", "good"): (10, 60, 26.63, 0)}
    stored = {(g["kind"], g["truth"]): g for g in json.loads((RUN / "summary.json").read_text(encoding="utf-8"))["groups"]}
    sol_only = sonnet_only = both = 0
    disagreements = []
    for (kind, truth), (errors, n, bound, sonnet_errors) in expected.items():
        rows = [r for r in results.values() if (r["kind"], r["truth"]) == (kind, truth)]
        correct = truth == "good"
        sol_err = sum(r["ok"] != correct for r in rows)
        son_err = sum(sonnet[r["id"]] != correct for r in rows)
        check(f"Sol {kind}/{truth} errors/n", [sol_err, len(rows)], [errors, n], "REPORT.md; paper table")
        check(f"Sol {kind}/{truth} one-sided 95% upper bound %", round(100 * judge.upper_bound(sol_err, len(rows)), 2), bound,
              "REPORT.md")
        check(f"Sonnet {kind}/{truth} errors/n", [son_err, len(rows)], [sonnet_errors, n], "REPORT.md; paper table")
        check(f"summary.json {kind}/{truth} errors", stored[(kind, truth)]["errors"], sol_err, "judge-openai-run/summary.json")
        sol_only += sum(r["ok"] != correct and sonnet[r["id"]] == correct for r in rows)
        sonnet_only += sum(r["ok"] == correct and sonnet[r["id"]] != correct for r in rows)
        both += sum(r["ok"] != correct and sonnet[r["id"]] != correct for r in rows)
        disagreements += [r["id"] for r in rows if r["ok"] != sonnet[r["id"]]]
    check("errors unique to Sol", sol_only, 12, "REPORT.md")
    check("errors unique to Sonnet", sonnet_only, 2, "REPORT.md")
    check("shared errors", both, 0, "REPORT.md")
    check("disagreements", len(disagreements), 14, "paper; PLAN-PANEL-ADJUDICATION.md")
    agreements = [r for r in results.values() if r["ok"] == sonnet[r["id"]]]
    check("agreements", len(agreements), 1146, "paper")
    check("agreements matching the benchmark label", sum(r["ok"] == (r["truth"] == "good") for r in agreements), 1146,
          "PLAN-PANEL-ADJUDICATION.md")
    refusals = [r for r in results.values() if (r["kind"], r["truth"]) == ("absent", "good") and r["ok"] is False]
    check("absent/good Sol refusals whose item reference is Shinde", sum(meta[r["id"]]["ref"] == "shinde" for r in refusals), 10,
          "REPORT.md")
    check("absent/good Sol refusals whose reason cites [0001] or incorporation",
          sum(bool(re.search(r"\[0001\]|incorporat", r["reason"], re.I)) for r in refusals), 10, "REPORT.md")
    print("disagreement ids:", ", ".join(sorted(disagreements)))

    failed = [c for c in CHECKS if not c[4]]
    for name, recount, reported, source, ok in CHECKS:
        shown = lambda v: (json.dumps(v)[:80] + "...") if len(json.dumps(v)) > 80 else json.dumps(v)
        print(f"{'match   ' if ok else 'MISMATCH'}  {name}: recount {shown(recount)}; recorded {shown(reported)}  [{source}]")
    print(f"{len(CHECKS)} checks, {len(failed)} mismatches")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
