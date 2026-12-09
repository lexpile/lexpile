"""Step 1: the full text a judge call sends (argv incl. --system-prompt, and stdin) for one `supports` and one
`absent` item, under whichever snapshot is on PYTHONPATH. No model is called: a fake runner records argv/stdin and
returns a canned verdict envelope.

    PYTHONPATH=<snap>/src python -B scripts/compare_prompts.py <snap>/examples <out.json>

Two builds per kind: (a) the pilot's stored Question fields (statement, shown) from pilot ITEMS.json, put through
this snapshot's Question/claude_judge; (b) the Question rebuilt from scratch by this snapshot's own facts.Teaches /
facts.Absent from this snapshot's matter files (so a changed matter loader or label format also shows).
"""
import hashlib
import json
import sys
from pathlib import Path

import patents
from patents import Matter, judge as J, adapters as A
from patents.facts import Teaches, Absent

EX, OUT = Path(sys.argv[1]), Path(sys.argv[2])
PILOT = Path(__file__).resolve().parents[2] / "pilot_miss" / "ITEMS.json"
pilot = {x["id"]: x for x in json.loads(PILOT.read_text(encoding="utf-8"))["items"]}

seen = []


def fake_runner(argv, stdin, timeout):
    seen.append({"argv": argv, "stdin": stdin})
    env = {"type": "result", "subtype": "success", "is_error": False, "result": '{"ok": true, "reason": "x"}',
           "modelUsage": {"claude-haiku-5-5": {}}, "usage": {}}
    return A.RunResult(0, json.dumps(env), "")


def sent(q):
    seen.clear()
    judge = A.claude_judge("claude-haiku-5-5", runner=fake_runner)
    judge(q)
    a = seen[-1]["argv"]
    sysp = a[a.index("--system-prompt") + 1]
    flags = [x for x in a[1:] if x != sysp]
    return {"argv_flags": flags, "system": sysp, "stdin": seen[-1]["stdin"],
            "system_sha256": hashlib.sha256(sysp.encode()).hexdigest(),
            "stdin_sha256": hashlib.sha256(seen[-1]["stdin"].encode()).hexdigest(),
            "flags_sha256": hashlib.sha256(json.dumps(flags).encode()).hexdigest()}


out = {"patents_file": patents.__file__, "PROMPT_VERSION": J.PROMPT_VERSION,
       "kind_versions": {k: J.kind_version(k) for k in ("supports", "absent")},
       "adapter": A.JUDGE_PROMPT, "KINDS_supports": J.KINDS["supports"], "KINDS_absent": J.KINDS["absent"]}
for pid in ("S-st1-G", "A-wa-G01"):
    x = pilot[pid]["question"]
    out[f"stored:{pid}"] = sent(J.Question(x["kind"], x["statement"], x["shown"], label=x["label"]))

rec = A.Recorder()
J.use_judge(rec, strict=True)
m1 = Matter.from_json(EX / "real_19082775" / "matter.json")
m3 = Matter.from_json(EX / "real_18411942" / "matter.json")
st = m1.references["strempke"]
p = st.passage("[0085]")
Teaches(st.cite(" ".join(p.split()[:8]), "[0085]"), pilot["S-st1-G"]["question"]["statement"])
Absent(m3.references["wang"], "a track saw rail")
J.use_judge(None)
for name, q in zip(("rebuilt:S-st1-G", "rebuilt:A-wa-G01"), rec.questions):
    out[name] = sent(q)
    out[name]["same_question_fields_as_pilot"] = {
        "statement": q.statement == pilot[name.split(":")[1]]["question"]["statement"],
        "shown": q.shown == pilot[name.split(":")[1]]["question"]["shown"]}
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items()
                                                         if kk.endswith("sha256") or kk.startswith("same")})
                  for k, v in out.items()}, indent=1))
