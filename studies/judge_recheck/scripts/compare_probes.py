"""Step 1 comparison (mechanics): (a) switch OFF at 59e5288 against 08c29f4, byte for byte; (b) switch ON against OFF
at 59e5288: what differs in the system line, the user prompt (stdin) and the CLI flags; (c) kind lines and hashes.
Writes work/prompt_comparison.json.

    python -B scripts/compare_probes.py
"""
import difflib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
old = json.loads((ROOT / "work" / "probe_08c29f4.json").read_text(encoding="utf-8"))
new = json.loads((ROOT / "work" / "probe_59e5288.json").read_text(encoding="utf-8"))
res = {"a_off_identical": {}, "b_on_vs_off": {}, "c_kinds": {}}
for k in ("KINDS_supports", "KINDS_absent", "kind_sha_supports", "kind_line_sha_absent", "kinds_sha_0_2",
          "kind_versions", "PROMPT_VERSION", "JUDGE_SYSTEM_sha256", "adapter_prompt_off"):
    res["c_kinds"][k] = {"08c29f4": old[k], "59e5288": new[k], "same": old[k] == new[k]}
for name, o in old["items"].items():
    a, b = o["off"], new["items"][name]["off"]
    res["a_off_identical"][name] = {f: a[f] == b[f] for f in ("system", "stdin", "argv_flags")}
    on = new["items"][name]["on"]
    d = {"system_same": on["system"] == b["system"], "flags_same": on["argv_flags"] == b["argv_flags"],
         "flags_off": b["argv_flags"], "flags_on": on["argv_flags"],
         "stdin_diff": [l for l in difflib.unified_diff(b["stdin"].splitlines(), on["stdin"].splitlines(), "off", "on",
                                                        lineterm="", n=0)]}
    res["b_on_vs_off"][name] = d
res["a_all_identical"] = all(all(v.values()) for v in res["a_off_identical"].values())
(ROOT / "work" / "prompt_comparison.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
print(json.dumps(res, indent=1, ensure_ascii=False))
