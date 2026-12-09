"""Subscription evidence: one non-judge call per model through the adapter's own runner and child environment,
with the adapter's flags but --output-format stream-json --verbose, so the init event reports apiKeySource.
Writes calls/keysource_probe.json. Not a judge call; counted separately."""
import json, sys, time
from pathlib import Path
from patents import adapters as A
ROOT = Path(__file__).resolve().parents[1]
out = []
for m in ("claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"):
    argv = A.cli_argv(m, "Answer with JSON only.")
    i = argv.index("--output-format"); argv[i + 1] = "stream-json"
    argv = argv[:2] + ["--verbose"] + argv[2:]
    res = A.cli_runner(argv, 'Reply with {"ok": true}', 120)
    init = [json.loads(l) for l in res.stdout.splitlines() if l.startswith("{") and '"init"' in l]
    env = {}
    try:
        env = A._envelope(res.stdout, True)
    except ValueError:
        pass
    out.append({"model": m, "t": time.strftime("%Y-%m-%dT%H:%M:%S"), "rc": res.returncode,
                "apiKeySource": init[0].get("apiKeySource") if init else None,
                "init_model": init[0].get("model") if init else None,
                "credential_expires_at_in_result": env.get("credential_expires_at"),
                "total_cost_usd_notional": env.get("total_cost_usd")})
(ROOT / "calls" / "keysource_probe.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
