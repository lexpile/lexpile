r"""All analysis for the second supports set (Sonnet only), from ITEMS.json, verdicts\, raw\, calls\ and, for the pooled
tables, the first set's frozen ITEMS.json and Sonnet main-run verdicts (..\judge_expand, read-only). Writes RESULTS.json,
TABLES.md and MISSES.md.

    python -B scripts/analyze.py

Scoring is on the cached verdict's parsed `ok` only (no reading of the judge's prose by code). Miss = bad item with ok
true; false refusal = sound item with ok false. An item with no verdict is left out of the counts and reported.
Pooled = the first set's 400 supports items (Sonnet main) + this set's 400 (same prompt, same commit 08c29f4).
"""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIRST = ROOT.parent / "judge_expand"
MODEL, RUN = "claude-sonnet-5-5", "main"
ITEMS = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
BY_ID = {x["id"]: x for x in ITEMS}
TYPES = ("t2", "t3", "t4", "t5", "t6", "t7")


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp(k, n, conf=0.95):
    """Exact two-sided Clopper-Pearson interval."""
    if n == 0:
        return (None, None)
    a = (1 - conf) / 2

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: 1 - binom_cdf(k - 1, n, p) < a)
    upper = 1.0 if k == n else solve(lambda p: binom_cdf(k, n, p) > a)
    return (round(lower, 4), round(upper, 4))


def upper_one_sided(k, n, conf=0.95):
    """Exact one-sided Clopper-Pearson upper bound."""
    if n == 0:
        return None
    if k == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if binom_cdf(k, n, mid) > 1 - conf else (lo, mid)
    return round((lo + hi) / 2, 5)


def rate(k, n):
    lo, hi = cp(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "ci95": [lo, hi],
            "upper95_one_sided": upper_one_sided(k, n)}


def load(root):
    p = root / "verdicts" / f"{MODEL}.{RUN}.json"
    s = root / "calls" / f"{MODEL}.{RUN}.summary.json"
    if not p.exists() or not s.exists():
        return {}
    cache = json.loads(p.read_text(encoding="utf-8"))
    keys = json.loads(s.read_text(encoding="utf-8"))["keys"]
    return {i: cache[k] for i, k in keys.items() if k in cache}


V = load(ROOT)
FIRST_ITEMS = [x for x in json.loads((FIRST / "ITEMS.json").read_text(encoding="utf-8"))["items"] if x["kind"] == "supports"]
FV = load(FIRST)


def ok(i, src=None):
    v = (src if src is not None else V).get(i)
    return None if v is None else bool(v["ok"])


def cell(xs, src=None):
    xs = [x for x in xs if ok(x["id"], src) is not None]
    bad = [x for x in xs if x["truth"] == "bad"]
    good = [x for x in xs if x["truth"] == "good"]
    return {"miss": rate(sum(ok(x["id"], src) for x in bad), len(bad)) if bad else None,
            "false_refusal": rate(sum(not ok(x["id"], src) for x in good), len(good)) if good else None}


def splits(xs, src=None):
    return {
        "all": cell(xs, src),
        "by_type": {t: cell([x for x in xs if x["fault"] and x["fault"]["type"] == t], src)["miss"] for t in TYPES},
        "sound_hard": cell([x for x in xs if x["truth"] == "good" and x["hard"]], src)["false_refusal"],
        "sound_ordinary": cell([x for x in xs if x["truth"] == "good" and not x["hard"]], src)["false_refusal"],
        "miss_on_hard": cell([x for x in xs if x["truth"] == "bad" and x["base"] == "hard"], src)["miss"],
        "miss_on_ordinary": cell([x for x in xs if x["truth"] == "bad" and x["base"] == "ordinary"], src)["miss"],
        "by_reference": {r: cell([x for x in xs if x["ref"] == r], src) for r in sorted({x["ref"] for x in xs})},
    }


res = {"items_sha256": hashlib.sha256((ROOT / "ITEMS.json").read_bytes()).hexdigest(),
       "first_items_sha256": hashlib.sha256((FIRST / "ITEMS.json").read_bytes()).hexdigest(),
       "model": MODEL, "run": RUN, "no_verdict": [x["id"] for x in ITEMS if ok(x["id"]) is None]}
res["this_set"] = splits(ITEMS)
res["passage_reused"] = {"reused": cell([x for x in ITEMS if x["passage_reused"]]),
                         "fresh": cell([x for x in ITEMS if not x["passage_reused"]]),
                         "n_items_reused": sum(x["passage_reused"] for x in ITEMS)}
res["first_set"] = splits(FIRST_ITEMS, FV)


def pool(a, b):
    if a is None or b is None:
        return None
    return rate(a["k"] + b["k"], a["n"] + b["n"])


t, f = res["this_set"], res["first_set"]
res["pooled"] = {
    "note": "first set supports (Sonnet main) + this set; same prompt (byte-identical, work/prompt_expand2.json), "
            "same library commit",
    "miss": pool(t["all"]["miss"], f["all"]["miss"]),
    "false_refusal": pool(t["all"]["false_refusal"], f["all"]["false_refusal"]),
    "sound_hard": pool(t["sound_hard"], f["sound_hard"]), "sound_ordinary": pool(t["sound_ordinary"], f["sound_ordinary"]),
    "by_type": {ty: pool(t["by_type"][ty], f["by_type"][ty]) for ty in TYPES},
    "miss_on_hard": pool(t["miss_on_hard"], f["miss_on_hard"]),
    "miss_on_ordinary": pool(t["miss_on_ordinary"], f["miss_on_ordinary"]),
}
res["preset_bounds_pooled_600"] = {k: upper_one_sided(k, 600) for k in range(5)}

# ---------------------------------------------------------------- calls, tokens, failures, retries
calls = defaultdict(float)
times = []
for p in sorted((ROOT / "raw").glob("*.jsonl")):
    for line in p.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        times.append(r["t"])
        try:
            e = json.loads(r["stdout"])
        except ValueError:
            e = {}
        u = e.get("usage") or {}
        calls["calls"] += 1
        calls["retry_prompts"] += bool(r.get("retry_prompt"))
        calls["failed"] += bool(r["rc"] != 0 or r["timed_out"] or e.get("is_error") or not e)
        calls["secs"] += r["secs"]
        calls["input_tokens"] += (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
        calls["output_tokens"] += u.get("output_tokens") or 0
        calls["credential_login_seen"] += bool(e.get("credential_expires_at"))
        calls["reported_model_matches"] += list((e.get("modelUsage") or {}).keys()) == [MODEL]
        calls["apiKeySource_none"] += (e.get("apiKeySource") == "none")
n = calls["calls"] or 1
res["calls"] = dict(calls, mean_secs=round(calls["secs"] / n, 1), mean_input_tokens=round(calls["input_tokens"] / n),
                    mean_output_tokens=round(calls["output_tokens"] / n))
res["first_call"], res["last_call"] = (min(times), max(times)) if times else (None, None)
summ = {}
for p in sorted((ROOT / "calls").glob("*.summary.json")):
    s = json.loads(p.read_text(encoding="utf-8"))
    summ[s["tag"]] = {k: s[k] for k in ("items", "answered", "calls", "failed_calls", "retried_verdicts", "unanswered",
                                        "errors", "stopped_at_5pct", "child_env_key_like_names", "judge_identity")}
res["run_summaries"] = summ

res["missed"] = [{"id": x["id"], "type": x["fault"]["type"], "base": x["base"], "passage_reused": x["passage_reused"],
                  "fault": x["fault"], "reason": V[x["id"]]["reason"]}
                 for x in ITEMS if x["truth"] == "bad" and ok(x["id"])]
res["false_refusals"] = [{"id": x["id"], "hard": x["hard"], "passage_reused": x["passage_reused"],
                          "reason": V[x["id"]]["reason"]} for x in ITEMS if x["truth"] == "good" and ok(x["id"]) is False]
(ROOT / "RESULTS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- TABLES.md
def fm(r):
    if not r:
        return "-"
    lo, hi = r["ci95"]
    return f"{r['k']}/{r['n']} = {100 * r['rate']:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"


def up(r):
    return "-" if not r else f"{100 * r['upper95_one_sided']:.2f}%"


L = ["# Second supports set, Sonnet only: tables (made by scripts/analyze.py; do not edit by hand)", "",
     f"ITEMS.json sha256 {res['items_sha256']}; first set ITEMS.json sha256 {res['first_items_sha256']}. "
     f"Judge {MODEL}, run {RUN}. Cells: k/n = rate [exact 95% CI, two-sided Clopper-Pearson]; upper = exact one-sided "
     "95% Clopper-Pearson upper bound. Miss = bad item passed (ok true); false refusal = sound item refused (ok false).",
     "", f"Items without a verdict: {len(res['no_verdict'])} {res['no_verdict']}", "",
     "## 1. Primary and pooled", "",
     "| set | supports miss | miss, one-sided 95% upper | false refusal | false refusal, one-sided 95% upper |",
     "|---|---|---|---|---|"]
for name, d in (("this set", t["all"]), ("first set (known before this set)", f["all"]),
                ("POOLED (first + this)", {"miss": res["pooled"]["miss"], "false_refusal": res["pooled"]["false_refusal"]})):
    L.append(f"| {name} | {fm(d['miss'])} | {up(d['miss'])} | {fm(d['false_refusal'])} | {up(d['false_refusal'])} |")
L += ["", "Pre-set pooled bounds (PLAN.md; one-sided 95% upper, k/600): "
      + ", ".join(f"{k} -> {100 * v:.2f}%" for k, v in res["preset_bounds_pooled_600"].items()) + ".", "",
      "## 2. Misses by fault type", "", "| set | " + " | ".join(TYPES) + " |", "|---" * (len(TYPES) + 1) + "|"]
L.append("| this set | " + " | ".join(fm(t["by_type"][ty]) for ty in TYPES) + " |")
L.append("| first set | " + " | ".join(fm(f["by_type"][ty]) for ty in TYPES) + " |")
L.append("| POOLED | " + " | ".join(fm(res["pooled"]["by_type"][ty]) for ty in TYPES) + " |")
L += ["", "## 3. Sound items: false refusals, hard vs ordinary; misses by the sound item the fault was planted in", "",
      "| set | refusal, hard | refusal, ordinary | miss on hard | miss on ordinary |", "|---|---|---|---|---|"]
for name, d in (("this set", t), ("first set", f), ("POOLED", res["pooled"])):
    L.append(f"| {name} | {fm(d['sound_hard'])} | {fm(d['sound_ordinary'])} | {fm(d['miss_on_hard'])} | "
             f"{fm(d['miss_on_ordinary'])} |")
L += ["", "## 4. This set: items on a reused passage (source or shown passage used by the pilot or the first set) vs fresh",
      "", f"Items flagged passage_reused: {res['passage_reused']['n_items_reused']}.", "",
      "| items | miss | false refusal |", "|---|---|---|"]
for name in ("fresh", "reused"):
    d = res["passage_reused"][name]
    L.append(f"| {name} | {fm(d['miss'])} | {fm(d['false_refusal'])} |")
L += ["", "## 5. This set by reference (miss; false refusal)", "", "| reference | miss | false refusal |", "|---|---|---|"]
for r, d in t["by_reference"].items():
    L.append(f"| {r} | {fm(d['miss'])} | {fm(d['false_refusal'])} |")
L += ["", "## 6. Every miss and false refusal of this set", "", "| item | what | type / hard | passage reused |", "|---|---|---|---|"]
for d in res["missed"]:
    L.append(f"| {d['id']} | miss | {d['type']} (on {d['base']}) | {d['passage_reused']} |")
for d in res["false_refusals"]:
    L.append(f"| {d['id']} | false refusal | {'hard' if d['hard'] else 'ordinary'} | {d['passage_reused']} |")
c = res["calls"]
L += ["", "## 7. Calls (from raw envelopes)", "",
      "| calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches | apiKeySource none | first call | last call |",
      "|---|---|---|---|---|---|---|---|---|---|---|",
      f"| {int(c.get('calls', 0))} | {int(c.get('retry_prompts', 0))} | {int(c.get('failed', 0))} | {c['mean_secs']} | "
      f"{c['mean_input_tokens']} | {c['mean_output_tokens']} | {int(c.get('credential_login_seen', 0))} | "
      f"{int(c.get('reported_model_matches', 0))} | {int(c.get('apiKeySource_none', 0))} | {res['first_call']} | {res['last_call']} |",
      "", "| run | items | answered | calls | failed calls | retried verdicts | unanswered | stopped at 5% |",
      "|---|---|---|---|---|---|---|---|"]
for tag, s in summ.items():
    L.append(f"| {tag} | {s['items']} | {s['answered']} | {s['calls']} | {s['failed_calls']} | {s['retried_verdicts']} | "
             f"{len(s['unanswered'])} | {s['stopped_at_5pct']} |")
(ROOT / "TABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- MISSES.md
M = ["# Every miss and every false refusal of the second supports set, quoted (made by scripts/analyze.py)", ""]
M += ["## Misses (bad item passed)", ""]
for d in res["missed"]:
    x = BY_ID[d["id"]]
    M += [f"### {d['id']} ({d['type']}, on a {d['base']} sound item{', passage reused' if d['passage_reused'] else ''})", "",
          f"- Statement: {x['question']['statement']}",
          f"- Planted: {json.dumps(x['fault'], ensure_ascii=False)}; sound version: {BY_ID[x['good_id']]['question']['statement']}",
          f"- Text shown: {x['question']['shown']}", f"- Sonnet reason: {d['reason']}", ""]
M += ["## False refusals (sound item refused)", ""]
for d in res["false_refusals"]:
    x = BY_ID[d["id"]]
    M += [f"### {d['id']} ({'hard' if d['hard'] else 'ordinary'}{', passage reused' if d['passage_reused'] else ''})", "",
          f"- Statement: {x['question']['statement']}", "- Planted: nothing (sound item)",
          f"- Text shown: {x['question']['shown']}", f"- Sonnet reason: {d['reason']}", ""]
(ROOT / "MISSES.md").write_text("\n".join(M) + "\n", encoding="utf-8")
print("\n".join(L[:14]))
