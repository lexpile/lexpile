"""Recount the Astra retrospective pilot from the released files.

Run after unzipping answers.zip in this study folder and in ../judge_openai:

    python -B verify/recount.py [--prompts]

--prompts also prints the SHA-256 of every blind and assisted prompt as sent (UTF-8 of the packet text). No model calls and no network; writes nothing. Rebuilds the 28 packets from the public B records with the
released runner (run_astra_pilot.load) and compares them with the frozen packets. Keeps two things apart:
the 14 observed Astra adjudications (live calls on the B disagreements) and the replay that combines them with
the 1,146 archived Sol/Sonnet agreements. Exit status 1 on any mismatch.
"""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
REPO = STUDY.parents[1]
B_STUDY = REPO / "studies" / "judge_openai"
RUN = STUDY / "panel-astra-pilot-run"
FIRST = STUDY / "panel-astra-pilot"
sys.path.insert(0, str(B_STUDY))
sys.path.insert(0, str(STUDY))
import run_openai_judge as b  # noqa: E402
b.LANE = B_STUDY  # load() reads b.LANE / "judge-openai-run" / "results.jsonl"; in the lane both runners shared one folder
import run_astra_pilot as astra  # noqa: E402
from lexpile.patentprosecution.officeaction import judge  # noqa: E402

CHECKS = []


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(name, recount, reported, source):
    CHECKS.append((name, recount, reported, source, recount == reported))


def uuid7_time(value):
    return datetime.fromtimestamp(int(value.replace("-", "")[:12], 16) / 1000, timezone.utc)


def main():
    freeze_bytes = (RUN / "freeze.json").read_bytes()
    freeze = json.loads(freeze_bytes)
    check("freeze packets_sha256", sha((RUN / "packets.json").read_bytes()), freeze["packets_sha256"], "panel-astra-pilot-run/freeze.json")
    check("freeze runner_sha256 (run_astra_pilot.py)", sha((STUDY / "run_astra_pilot.py").read_bytes()), freeze["runner_sha256"], "freeze.json")
    check("freeze plan_sha256 (PLAN-PANEL-ADJUDICATION.md)", sha((STUDY / "PLAN-PANEL-ADJUDICATION.md").read_bytes()), freeze["plan_sha256"], "freeze.json")
    check("freeze execution_plan_sha256 (PANEL-PILOT-PROTOCOL.md)", sha((STUDY / "PANEL-PILOT-PROTOCOL.md").read_bytes()), freeze["execution_plan_sha256"], "freeze.json")
    check("freeze benchmark_runner_sha256 (../judge_openai/run_openai_judge.py)", sha((B_STUDY / "run_openai_judge.py").read_bytes()), freeze["benchmark_runner_sha256"], "freeze.json")
    check("freeze command equals released runner command", freeze["command"], astra.COMMAND, "run_astra_pilot.py")
    tsq = (RUN / "freeze.tsq").read_bytes()
    check("timestamp request imprint equals SHA-256 of freeze.json", tsq[-35:-3].hex(), sha(freeze_bytes), "panel-astra-pilot-run/freeze.tsq")
    first = json.loads((FIRST / "freeze.json").read_bytes())
    check("first attempt request imprint equals SHA-256 of its freeze.json", (FIRST / "freeze.tsq").read_bytes()[-35:-3].hex(),
          sha((FIRST / "freeze.json").read_bytes()), "panel-astra-pilot/freeze.tsq")
    check("first attempt froze the same packets", first["packets_sha256"], freeze["packets_sha256"], "panel-astra-pilot/freeze.json")
    print("first attempt hashes not matching released files (versions not retained): " + ", ".join(
        k for k in ("runner_sha256", "execution_plan_sha256", "plan_sha256", "benchmark_runner_sha256") if first[k] != freeze[k]))

    rebuilt = astra.load()
    check("packets rebuilt from public B records equal the frozen packets.json",
          sha(json.dumps(rebuilt, ensure_ascii=False).encode("utf-8")), freeze["packets_sha256"], "freeze.json")
    packets = {p["id"]: p for p in json.loads((RUN / "packets.json").read_text(encoding="utf-8"))}
    check("packets: disagreements", sum(p["disagreement"] for p in packets.values()), 14, "PANEL-PILOT-PROTOCOL.md")
    check("packets: agreement controls", sum(not p["disagreement"] for p in packets.values()), 14, "PANEL-PILOT-PROTOCOL.md")
    check("controls matched on kind and truth", sorted(Counter((p["kind"], p["truth"]) for p in packets.values() if p["disagreement"]).items()),
          sorted(Counter((p["kind"], p["truth"]) for p in packets.values() if not p["disagreement"]).items()), "PANEL-PILOT-PROTOCOL.md")

    rows = [json.loads(x) for x in (RUN / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    check("Astra calls recorded", len(rows), 56, "REPORT.md")
    check("Astra calls failed", sum(r["failed"] for r in rows), 0, "REPORT.md; status.json")
    attempts = [json.loads(x) for x in (RUN / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]
    check("attempt ledger equals result rows (id, arm)", sorted((a["id"], a["arm"]) for a in attempts), sorted((r["id"], r["arm"]) for r in rows), "attempts.jsonl")
    threads, times, mismatched = set(), [], []
    for r in rows:
        events = [json.loads(x) for x in (RUN / f"{r['id']}-{r['arm']}.jsonl").read_text(encoding="utf-8").splitlines()]
        started = [e["thread_id"] for e in events if e["type"] == "thread.started"]
        threads.update(started)
        times.extend(uuid7_time(t) for t in started)
        message = [e["item"]["text"] for e in events if e["type"] == "item.completed" and e["item"].get("type") == "agent_message"][-1]
        answer = b.adapters.extract_json(message)
        if (answer["verdict"], answer["reason"]) != (r["verdict"], r["reason"]):
            mismatched.append(f"{r['id']}-{r['arm']}")
    check("event logs whose final verdict differs from results.jsonl", mismatched, [], "events vs results.jsonl")
    check("distinct Codex threads (blind and assisted in separate sessions)", len(threads), 56, "PANEL-PILOT-PROTOCOL.md")
    token = datetime(2026, 12, 10, 20, 14, 0, tzinfo=timezone.utc)
    check("first Astra thread start is after the RFC 3161 time (20:14:00 UTC)", min(times) > token, True, "freeze.tsr")
    print(f"Astra thread start times (UUIDv7): {min(times).isoformat()} to {max(times).isoformat()}")

    def correct(r):
        return r["verdict"] == ("accept" if r["truth"] == "good" else "reject")

    # Observed: the 14 live adjudications on the B disagreements.
    for arm, right, unresolved in (("assisted", 13, 0), ("blind", 12, 0)):
        d = [r for r in rows if r["disagreement"] and r["arm"] == arm]
        check(f"observed {arm}: disputes", len(d), 14, "REPORT.md")
        check(f"observed {arm}: correct on disputes", sum(map(correct, d)), right, "REPORT.md; paper")
        check(f"observed {arm}: unresolved on disputes", sum(r["verdict"] == "unresolved" for r in d), unresolved, "REPORT.md")
        c = [r for r in rows if not r["disagreement"] and r["arm"] == arm]
        check(f"observed {arm}: correct on agreement controls", [sum(map(correct, c)), len(c)], [14, 14], "REPORT.md")
    assisted = [r for r in rows if r["disagreement"] and r["arm"] == "assisted"]
    blind = [r for r in rows if r["disagreement"] and r["arm"] == "blind"]
    check("observed assisted: faulty items rejected / faulty", [sum(r["verdict"] == "reject" for r in assisted if r["truth"] == "bad"),
          sum(r["truth"] == "bad" for r in assisted)], [3, 3], "REPORT.md; paper")
    check("observed assisted: sound items accepted / sound", [sum(r["verdict"] == "accept" for r in assisted if r["truth"] == "good"),
          sum(r["truth"] == "good" for r in assisted)], [10, 11], "REPORT.md; paper")
    check("observed blind: sound items accepted", sum(r["verdict"] == "accept" for r in blind if r["truth"] == "good"), 11, "REPORT.md")
    check("observed blind: faulty items accepted", sum(r["verdict"] == "accept" for r in blind if r["truth"] == "bad"), 2, "REPORT.md; paper")
    wrong = [r["id"] for r in assisted if not correct(r)]
    check("observed assisted: the remaining error", wrong, ["judge_expand-S-sy7-G"], "REPORT.md")

    # Replay: archived Sol/Sonnet agreements unchanged, assisted Astra verdict on each disagreement.
    sol = {r["id"]: r for r in map(json.loads, (B_STUDY / "judge-openai-run" / "results.jsonl").read_text(encoding="utf-8").splitlines())}
    verdict = {r["id"]: r["verdict"] for r in assisted}
    fa = fr = unresolved = faulty = sound = agreements = 0
    for name, r in sol.items():
        if r["ok"] == r["sonnet"]:
            agreements += 1
            decision = "accept" if r["ok"] else "reject"
        else:
            decision = verdict[name]
        unresolved += decision == "unresolved"
        if r["truth"] == "bad":
            faulty += 1
            fa += decision == "accept"
        else:
            sound += 1
            fr += decision == "reject"
    check("replay: archived agreements kept unchanged", agreements, 1146, "paper")
    check("replay: false accepts / faulty items", [fa, faulty], [0, 900], "REPORT.md; paper")
    check("replay: false refusals / sound items", [fr, sound], [1, 260], "REPORT.md; paper")
    check("replay: unresolved", unresolved, 0, "REPORT.md")
    check("replay: nominal one-sided 95% upper bound for 0/900 (%)", round(100 * judge.upper_bound(0, 900), 2), 0.33, "REPORT.md")
    check("plan: nominal one-sided 95% upper bound for 0/14 (%)", round(100 * judge.upper_bound(0, 14), 1), 19.3, "PLAN-PANEL-ADJUDICATION.md")
    check("plan: discordance rate (%)", round(100 * 14 / 1160, 2), 1.21, "PLAN-PANEL-ADJUDICATION.md")

    if "--prompts" in sys.argv:
        for name, p in sorted(packets.items()):
            print(f"prompt sha256 {name}: blind {sha(p['blind'].encode())} assisted {sha(p['assisted'].encode())}")

    failed = [c for c in CHECKS if not c[4]]
    for name, recount, reported, source, ok in CHECKS:
        shown = lambda v: (json.dumps(v, default=str)[:80] + "...") if len(json.dumps(v, default=str)) > 80 else json.dumps(v, default=str)
        print(f"{'match   ' if ok else 'MISMATCH'}  {name}: recount {shown(recount)}; recorded {shown(reported)}  [{source}]")
    print(f"{len(CHECKS)} checks, {len(failed)} mismatches")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
