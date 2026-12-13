from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import os
import re
import subprocess
import sys
import zipfile

import run_reader_annotations as codex

LANE = Path(__file__).resolve().parent
ROOT = LANE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lexpile.patentprosecution.officeaction import adapters, judge

OUT = LANE / "judge-openai-run"
STUDIES = {
    "judge_expand": "0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1",
    "judge_expand2": "f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf",
}
SYSTEM_HASH = "c64b4504b0cf98097c3a45b8eee66cb1b2a48d92b817771febaf697cbe10ffbc"
LIMITS = {("supports", "bad"): 600, ("supports", "good"): 200,
          ("absent", "bad"): 300, ("absent", "good"): 60}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inputs():
    assert sha(adapters.JUDGE_SYSTEM.encode()) == SYSTEM_HASH
    items = []
    for study, expected_hash in STUDIES.items():
        folder = ROOT / "studies" / study
        with zipfile.ZipFile(folder / "answers.zip") as archive:
            data = (folder / "ITEMS.json").read_bytes() if (folder / "ITEMS.json").is_file() else archive.read("ITEMS.json")
            assert sha(data) == expected_hash
            summary = json.loads(archive.read("calls/claude-sonnet-5-5.main.summary.json"))
            original = json.loads(archive.read("verdicts/claude-sonnet-5-5.main.json"))
            originals = {}
            for line in archive.read("raw/claude-sonnet-5-5.main.jsonl").splitlines():
                call = json.loads(line)
                if not call["retry_prompt"]:
                    assert call["system_sha256"] == SYSTEM_HASH
                    originals[call["item"]] = call["stdin_sha256"]
        for item in json.loads(data)["items"]:
            question = judge.Question(**item["question"])
            prompt = adapters.judge_prompt(question)
            item_id = item["id"]
            assert sha(prompt.encode()) == item["prompt_sha256"] == originals[item_id], (study, item_id)
            items.append({"id": f"{study}-{item_id}", "kind": item["kind"], "truth": item["truth"],
                          "prompt": prompt, "sonnet": original[summary["keys"][item_id]]["ok"]})
    assert len(items) == len({item["id"] for item in items}) == 1160
    assert Counter((item["kind"], item["truth"]) for item in items) == LIMITS
    return sorted(items, key=lambda item: sha(("openai-judge-v1:" + item["id"]).encode()))


def run(item, environment):
    key = item["id"]
    events_path = OUT / f"{key}.events.jsonl"
    errors_path = OUT / f"{key}.stderr.txt"
    record = {k: item[k] for k in ("id", "kind", "truth", "sonnet")}
    record["ok"] = None
    record["quota"] = False
    try:
        with events_path.open("xb") as events, errors_path.open("xb") as errors:
            result = subprocess.run(codex.COMMAND, cwd=LANE, env=environment, stdout=events, stderr=errors,
                                    input=(adapters.JUDGE_SYSTEM + "\n\n" + item["prompt"]).encode(), timeout=300)
        record["exit_code"] = result.returncode
        events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
        messages = []
        for event in events:
            output = event.get("item", {})
            if output.get("type") in {"command_execution", "mcp_tool_call", "web_search"}:
                raise ValueError("Unexpected tool use")
            if event["type"] == "item.completed" and output.get("type") == "agent_message":
                messages.append(output["text"])
        if result.returncode or not any(event["type"] == "turn.completed" for event in events):
            diagnostic = errors_path.read_text(encoding="utf-8", errors="replace") + "\n".join(
                json.dumps(event) for event in events if event["type"] in {"error", "turn.failed"}
            )
            record["quota"] = bool(re.search(r"rate.limit|usage limit|quota|too many requests", diagnostic, re.I))
            raise ValueError("Codex turn failed")
        record["ok"], record["reason"] = adapters.parse_verdict(messages[-1])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired) as error:
        record["failure"] = str(error)
    return record


def report(items, results, stop):
    groups = []
    for (kind, truth), size in LIMITS.items():
        scored = [row for row in results if (row["kind"], row["truth"]) == (kind, truth)]
        judged = [row for row in scored if row["ok"] is not None]
        correct = truth == "good"
        misses = sum(row["ok"] != correct for row in judged)
        unresolved = size - len(judged)
        groups.append(dict(kind=kind, truth=truth, planned=size, attempted=len(scored), judged=len(judged),
                           errors=misses, unresolved=unresolved,
                           upper_95=judge.upper_bound(misses, len(judged)) if judged else None,
                           worst_case_upper_95=judge.upper_bound(misses + unresolved, size),
                           openai_only_error=sum(row["ok"] != correct and row["sonnet"] == correct for row in judged),
                           sonnet_only_error=sum(row["ok"] == correct and row["sonnet"] != correct for row in judged),
                           both_error=sum(row["ok"] != correct and row["sonnet"] != correct for row in judged)))
    summary = {"attempted": len(results), "planned": len(items), "status": stop, "groups": groups}
    temporary = OUT / "summary.tmp"
    temporary.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    temporary.replace(OUT / "summary.json")


def main():
    items = inputs()
    if sys.argv[1:] == ["--preflight"]:
        print("Verified all 1,160 frozen items, prompts, and Sonnet pairings.")
        return
    assert not sys.argv[1:]
    OUT.mkdir(exist_ok=False)
    environment = dict(os.environ)
    for key in ("OPENAI_API_KEY", "CODEX_API_KEY", "CODEX_ACCESS_TOKEN"):
        environment.pop(key, None)
    authentication = subprocess.check_output(["codex", "login", "status"], env=environment,
                                             stderr=subprocess.STDOUT, text=True).strip()
    assert authentication == "Logged in using ChatGPT", authentication
    frozen_files = [Path(__file__), LANE / "PLAN-JUDGE-OPENAI.md",
                    Path(codex.__file__), Path(adapters.__file__), Path(judge.__file__)]
    freeze = {"time_utc": datetime.now(timezone.utc).isoformat(), "auth": authentication,
              "cli_version": subprocess.check_output(["codex", "--version"], env=environment, text=True).strip(),
              "command": codex.COMMAND, "sha256": {path.name: sha(path.read_bytes()) for path in frozen_files},
              "system_sha256": SYSTEM_HASH, "item_file_sha256": STUDIES, "workers": 2, "cap": len(items)}
    (OUT / "freeze.json").write_text(json.dumps(freeze, indent=2), encoding="utf-8")
    results = []
    failures = 0
    stop = "complete"
    with ThreadPoolExecutor(max_workers=2) as pool, (OUT / "results.jsonl").open("x", encoding="utf-8") as ledger, (OUT / "attempts.jsonl").open("x", encoding="utf-8") as attempts:
        for index in range(0, len(items), 2):
            batch = items[index:index + 2]
            for item in batch:
                attempts.write(json.dumps({"id": item["id"], "prompt_sha256": sha(item["prompt"].encode())}) + "\n")
            attempts.flush()
            print(f"Launching {index + 1}–{index + len(batch)} of {len(items)}", flush=True)
            for row in pool.map(lambda item: run(item, environment), batch):
                results.append(row)
                failures += row["ok"] is None
                ledger.write(json.dumps(row, ensure_ascii=False) + "\n")
            ledger.flush()
            if any(row["quota"] for row in results[-len(batch):]):
                stop = "stopped on quota or rate limit"
                break
            if len(results) >= 24 and failures / len(results) > 0.05:
                stop = "stopped above 5% failed attempts"
                break
            if len(results) % 24 == 0:
                report(items, results, "running")
    report(items, results, stop)
    print(f"{stop}: {len(results)} attempted, {failures} failed", flush=True)


if __name__ == "__main__":
    main()

