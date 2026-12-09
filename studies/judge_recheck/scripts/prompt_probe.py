"""Step 1 probe: the full text a judge call sends (argv flags, --system-prompt, stdin) for stored items of the two
frozen sets, under whichever snapshot is on PYTHONPATH. No model is called: a fake runner records argv/stdin and
returns a canned envelope. With the recheck switch (if this snapshot has it) both OFF and ON are captured.

    PYTHONPATH=<snap>/src python -B scripts/prompt_probe.py <out.json>

Items: the first supports item and the first absent item of judge_expand/ITEMS.json and the first item of
judge_expand2/ITEMS.json, each built from its stored question fields exactly as the runners do.
"""
import hashlib
import inspect
import json
import sys
from pathlib import Path

import patents
from patents import judge as J, adapters as A

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1])
sets = {"first": ROOT.parent / "judge_expand" / "ITEMS.json", "second": ROOT.parent / "judge_expand2" / "ITEMS.json"}
items = {s: json.loads(p.read_text(encoding="utf-8"))["items"] for s, p in sets.items()}
pick = {"first:" + next(x for x in items["first"] if x["kind"] == "supports")["id"]: None,
        "first:" + next(x for x in items["first"] if x["kind"] == "absent")["id"]: None,
        "second:" + items["second"][0]["id"]: None}
by = {f"{s}:{x['id']}": x for s in items for x in items[s]}
seen = []


def fake_runner(argv, stdin, timeout):
    seen.append({"argv": argv, "stdin": stdin})
    env = {"type": "result", "subtype": "success", "is_error": False,
           "result": '{"reason": "approve: x", "ok": true}' if "approve:" in stdin else '{"ok": true, "reason": "x"}',
           "modelUsage": {"claude-sonnet-5-5": {}}, "usage": {}}
    return A.RunResult(0, json.dumps(env), "")


def sent(q, **kw):
    seen.clear()
    A.claude_judge("claude-sonnet-5-5", runner=fake_runner, **kw)(q)
    a = seen[-1]["argv"]
    sysp = a[a.index("--system-prompt") + 1]
    flags = [x for x in a[1:] if x != sysp]
    return {"argv_flags": flags, "system": sysp, "stdin": seen[-1]["stdin"], "calls": len(seen),
            "system_sha256": hashlib.sha256(sysp.encode()).hexdigest(),
            "stdin_sha256": hashlib.sha256(seen[-1]["stdin"].encode()).hexdigest(),
            "flags_sha256": hashlib.sha256(json.dumps(flags).encode()).hexdigest()}


has_switch = "recheck" in inspect.signature(A.claude_judge).parameters
out = {"patents_file": patents.__file__, "PROMPT_VERSION": J.PROMPT_VERSION, "has_recheck_switch": has_switch,
       "kind_versions": {k: J.kind_version(k) for k in ("supports", "absent")},
       "KINDS_supports": J.KINDS["supports"], "KINDS_absent": J.KINDS["absent"],
       "kind_sha_supports": J.kind_sha("supports"),
       "kind_line_sha_absent": hashlib.sha256(J.KINDS["absent"].encode()).hexdigest(),
       "kinds_sha_0_2": J.kinds_sha(), "JUDGE_SYSTEM_sha256": hashlib.sha256(A.JUDGE_SYSTEM.encode()).hexdigest(),
       "adapter_prompt_off": A.JUDGE_PROMPT, "items": {}}
for name in pick:
    x = by[name]["question"]
    q = J.Question(x["kind"], x["statement"], x["shown"], label=x["label"])
    out["items"][name] = {"off": sent(q)}
    if has_switch:
        out["items"][name]["on"] = sent(q, recheck=True)
if has_switch:
    out["adapter_prompt_on"] = A.RECHECK_PROMPT
    out["escalation_model"] = A.ESCALATION_MODEL
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps({k: v for k, v in out.items() if k != "items"}, indent=1)[:1500])
