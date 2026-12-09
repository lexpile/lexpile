r"""All analysis for the pilot, from ITEMS.json, verdicts\, raw\ and calls\. Writes RESULTS.json and TABLES.md.

    python -B scripts/analyze.py
Scoring is on the cached verdict's parsed `ok` only. Miss = bad item with ok true; false refusal = good item with
ok false. An item with no verdict for a model is left out of that model's counts (and of any panel with it).
"""
import hashlib
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]
SHORT = {"claude-haiku-5-5": "Haiku", "claude-sonnet-5-5": "Sonnet", "claude-opus-5-5": "Opus"}
ITEMS = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
BY_ID = {x["id"]: x for x in ITEMS}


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


def rate(k, n):
    lo, hi = cp(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "ci95": [lo, hi]}


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return round(min(1.0, 2 * binom_cdf(min(b, c), n, 0.5)), 4)


def load(model, run):
    p = ROOT / "verdicts" / f"{model}.{run}.json"
    s = ROOT / "calls" / f"{model}.{run}.summary.json"
    if not p.exists() or not s.exists():
        return {}, set()
    cache = json.loads(p.read_text(encoding="utf-8"))
    keys = json.loads(s.read_text(encoding="utf-8"))["keys"]
    out = {i: cache[k] for i, k in keys.items() if k in cache}
    return out, set(cache)


V, R, keysets = {}, {}, {}
for m in MODELS:
    V[m], keysets[m] = load(m, "main")
    R[m], _ = load(m, "repeat")
models = [m for m in MODELS if V[m]]
key_overlap = {f"{SHORT[a]}&{SHORT[b]}": len(keysets[a] & keysets[b]) for a, b in itertools.combinations(models, 2)}


def ok(m, i, src=None):
    v = (src or V)[m].get(i)
    return None if v is None else bool(v["ok"])


def cell(m, pred):
    """(misses or refusals, n) over items satisfying pred, for model m."""
    xs = [x for x in ITEMS if pred(x) and ok(m, x["id"]) is not None]
    bad = [x for x in xs if x["truth"] == "bad"]
    good = [x for x in xs if x["truth"] == "good"]
    return {"miss": rate(sum(ok(m, x["id"]) for x in bad), len(bad)) if bad else None,
            "false_refusal": rate(sum(not ok(m, x["id"]) for x in good), len(good)) if good else None}


res = {"items_sha256": hashlib.sha256((ROOT / "ITEMS.json").read_bytes()).hexdigest(), "models": models,
       "key_overlap_between_model_caches": key_overlap, "single": {}, "by_type": {}, "by_grade": {}, "by_maker": {},
       "by_reference": {}}
for m in models:
    res["single"][m] = {k: cell(m, lambda x, k=k: x["kind"] == k) for k in ("supports", "absent")}
    # added after the main run (post hoc cut, labelled as such): supports without the dropped-qualifier type
    res["single"][m]["supports_excl_t1"] = cell(
        m, lambda x: x["kind"] == "supports" and not (x["fault"] and x["fault"]["type"] == "t1"))
    res["by_type"][m] = {}
    for k in ("supports", "absent"):
        types = sorted({x["fault"]["type"] for x in ITEMS if x["kind"] == k and x["fault"]})
        res["by_type"][m][k] = {t: cell(m, lambda x, k=k, t=t: x["kind"] == k and x["fault"] and x["fault"]["type"] == t)["miss"]
                                for t in types}
        res["by_grade"].setdefault(m, {})[k] = {g: cell(m, lambda x, k=k, g=g: x["kind"] == k and x["grade"] == g)["miss"]
                                                for g in ("subtle", "plain")}
        res["by_maker"].setdefault(m, {})[k] = {w: cell(m, lambda x, k=k, w=w: x["kind"] == k and x["maker"] == w)["miss"]
                                                for w in ("rule", "opus")}
        res["by_reference"].setdefault(m, {})[k] = {r: cell(m, lambda x, k=k, r=r: x["kind"] == k and x["ref"] == r)
                                                    for r in sorted({x["ref"] for x in ITEMS if x["kind"] == k})}

# panels, rule "all must pass"
panels = {}
for size in (2, 3):
    for combo in itertools.combinations(models, size):
        name = "+".join(SHORT[m] for m in combo)
        panels[name] = {}
        for k in ("supports", "absent"):
            xs = [x for x in ITEMS if x["kind"] == k and all(ok(m, x["id"]) is not None for m in combo)]
            bad = [x for x in xs if x["truth"] == "bad"]
            good = [x for x in xs if x["truth"] == "good"]
            jm = sum(all(ok(m, x["id"]) for m in combo) for x in bad)
            jr = sum(any(not ok(m, x["id"]) for m in combo) for x in good)
            singles_m = [sum(ok(m, x["id"]) for x in bad) / len(bad) for m in combo] if bad else []
            singles_r = [sum(not ok(m, x["id"]) for x in good) / len(good) for m in combo] if good else []
            panels[name][k] = {"joint_miss": rate(jm, len(bad)), "joint_false_refusal": rate(jr, len(good)),
                               "independence_predicted_miss": round(math.prod(singles_m), 5) if singles_m else None,
                               "independence_predicted_false_refusal":
                                   round(1 - math.prod(1 - r for r in singles_r), 5) if singles_r else None}
res["panels"] = panels
res["miss_matrix"] = {x["id"]: {SHORT[m]: ok(m, x["id"]) for m in models}
                      for x in ITEMS if x["truth"] == "bad" and any(ok(m, x["id"]) for m in models)}
res["refusal_matrix"] = {x["id"]: {SHORT[m]: ok(m, x["id"]) for m in models}
                         for x in ITEMS if x["truth"] == "good" and any(ok(m, x["id"]) is False for m in models)}

# paired comparisons
paired = {}
h = "claude-haiku-5-5"
for o in [m for m in models if m != h]:
    if h not in models:
        break
    paired[f"Haiku vs {SHORT[o]}"] = {}
    for k in ("supports", "absent"):
        for truth, err in (("bad", lambda m, i: ok(m, i)), ("good", lambda m, i: not ok(m, i))):
            xs = [x["id"] for x in ITEMS if x["kind"] == k and x["truth"] == truth
                  and ok(h, x["id"]) is not None and ok(o, x["id"]) is not None]
            b = sum(err(h, i) and not err(o, i) for i in xs)
            c = sum(err(o, i) and not err(h, i) for i in xs)
            paired[f"Haiku vs {SHORT[o]}"][f"{k} {'misses' if truth == 'bad' else 'false refusals'}"] = {
                "n": len(xs), "haiku_only": b, f"{SHORT[o].lower()}_only": c, "both": sum(err(h, i) and err(o, i) for i in xs),
                "mcnemar_exact_p": mcnemar(b, c)}
res["paired"] = paired

# run-to-run agreement on the repeated fifth
agree = {}
for m in models:
    ids = [i for i in R[m] if i in V[m]]
    flips = [i for i in ids if R[m][i]["ok"] != V[m][i]["ok"]]
    agree[m] = {"n": len(ids), "agree": len(ids) - len(flips), "rate": round((len(ids) - len(flips)) / len(ids), 4) if ids else None,
                "flips": [{"id": i, "truth": BY_ID[i]["truth"], "main_ok": V[m][i]["ok"], "repeat_ok": R[m][i]["ok"]}
                          for i in flips]}
res["repeat_agreement"] = agree

# calls, tokens, seconds, parse retries, failures
calls = {}
for p in sorted((ROOT / "raw").glob("*.jsonl")):
    model, run = p.name.split(".")[0], p.name.split(".")[1]
    for line in p.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        try:
            e = json.loads(r["stdout"])
        except ValueError:
            e = {}
        u = e.get("usage") or {}
        kind = BY_ID[r["item"]]["kind"] if r.get("item") in BY_ID else "?"
        c = calls.setdefault(model, {}).setdefault(run, {}).setdefault(kind, defaultdict(float))
        c["calls"] += 1
        c["retry_prompts"] += bool(r.get("retry_prompt"))
        c["failed"] += bool(r["rc"] != 0 or r["timed_out"] or e.get("is_error") or not e)
        c["secs"] += r["secs"]
        c["input_tokens"] += (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
        c["output_tokens"] += u.get("output_tokens") or 0
        c["credential_login_seen"] += bool(e.get("credential_expires_at"))
        c["reported_model_matches"] += list((e.get("modelUsage") or {}).keys()) == [model]
for m in calls:
    for run in calls[m]:
        for k, c in calls[m][run].items():
            n = c["calls"]
            calls[m][run][k] = dict(c, mean_secs=round(c["secs"] / n, 1), mean_input_tokens=round(c["input_tokens"] / n),
                                    mean_output_tokens=round(c["output_tokens"] / n))
res["calls"] = calls
res["calls_total"] = {m: int(sum(c["calls"] for run in calls[m].values() for c in run.values())) for m in calls}
res["calls_total_all"] = sum(res["calls_total"].values())
summ = {}
for p in sorted((ROOT / "calls").glob("*.summary.json")):
    s = json.loads(p.read_text(encoding="utf-8"))
    summ[s["tag"]] = {k: s[k] for k in ("items", "answered", "calls", "failed_calls", "retried_verdicts", "unanswered",
                                        "stopped_at_5pct", "child_env_key_like_names", "judge_identity")}
res["run_summaries"] = summ
probe = ROOT / "calls" / "keysource_probe.json"
res["keysource_probe"] = json.loads(probe.read_text(encoding="utf-8")) if probe.exists() else None

# every missed bad item, with the judge's reason
missed = []
for x in ITEMS:
    if x["truth"] != "bad":
        continue
    for m in models:
        if ok(m, x["id"]):
            missed.append({"id": x["id"], "model": SHORT[m], "kind": x["kind"], "type": x["fault"]["type"],
                           "grade": x["grade"], "maker": x["maker"], "statement": x["question"]["statement"],
                           "change": x["fault"], "shown_label": x["question"]["shown"].split("]")[0] + "]",
                           "reason": V[m][x["id"]]["reason"], "by": V[m][x["id"]]["by"]})
res["missed"] = missed
res["false_refusals"] = [{"id": x["id"], "model": SHORT[m], "kind": x["kind"], "statement": x["question"]["statement"],
                          "reason": V[m][x["id"]]["reason"]}
                         for x in ITEMS if x["truth"] == "good" for m in models if ok(m, x["id"]) is False]

# gate arithmetic (not a measurement of pi)
gate = []
cands = [(SHORT[m], res["single"][m]) for m in models] + [(n, p) for n, p in panels.items()]
for name, d in cands:
    for k in [k for k in ("supports", "supports_excl_t1", "absent") if k in d]:
        mm = d[k].get("miss") or d[k].get("joint_miss")
        rr = d[k].get("false_refusal") or d[k].get("joint_false_refusal")
        if not mm or not rr:
            continue
        for which, a in (("observed", mm["rate"]), ("upper95", mm["ci95"][1])):
            b = rr["rate"]
            for pi in (0.02, 0.05, 0.10):
                q = pi * a / (pi * a + (1 - pi) * (1 - b)) if a > 0 else 0.0
                gate.append({"judge": name, "kind": k, "a": which, "a_value": a, "b": b, "pi": pi, "q": round(q, 5),
                             "N_max_for_0.99": (math.floor(0.01 / q + 1e-9) if q > 0 else "unbounded")})
res["gate_arithmetic"] = {"note": "arithmetic on a pilot, not a measurement of pi; q = pi*a/(pi*a+(1-pi)(1-b)); "
                                  "N_max = largest N with 1 - N*q >= 0.99", "rows": gate}
(ROOT / "RESULTS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")

# ---------------------------------------------------------------- TABLES.md
def f(r):
    if not r:
        return "-"
    lo, hi = r["ci95"]
    return f"{r['k']}/{r['n']} = {100 * r['rate']:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"


L = ["# Pilot tables (made by scripts/analyze.py; do not edit by hand)", "",
     f"ITEMS.json sha256 {res['items_sha256']}. Cells: k/n = rate [exact 95% CI]. Miss = bad item passed; "
     "false refusal = good item refused.", ""]
L += ["## 1. Single judges", "", "| model | supports miss | supports false refusal | absent miss | absent false refusal | "
      "supports miss excl. t1 (post hoc) |", "|---|---|---|---|---|---|"]
for m in models:
    s = res["single"][m]
    L.append(f"| {SHORT[m]} | {f(s['supports']['miss'])} | {f(s['supports']['false_refusal'])} | {f(s['absent']['miss'])} | "
             f"{f(s['absent']['false_refusal'])} | {f(s['supports_excl_t1']['miss'])} |")
for title, key in (("2. Miss rate by fault type", "by_type"), ("3. Miss rate by grade", "by_grade"),
                   ("4. Miss rate by who made the fault (rule-made edit vs Opus-written)", "by_maker")):
    L += ["", f"## {title}", ""]
    for k in ("supports", "absent"):
        cols = list(res[key][models[0]][k].keys())
        L += [f"**{k}**", "", "| model | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
        for m in models:
            L.append(f"| {SHORT[m]} | " + " | ".join(f(res[key][m][k][c]) for c in cols) + " |")
        L.append("")
L += ["## 5. By reference", ""]
for k in ("supports", "absent"):
    refs = list(res["by_reference"][models[0]][k].keys())
    L += [f"**{k}** (miss / false refusal)", "", "| model | " + " | ".join(refs) + " |", "|---" * (len(refs) + 1) + "|"]
    for m in models:
        L.append(f"| {SHORT[m]} | " + " | ".join(
            f"{f(res['by_reference'][m][k][r]['miss'])}; {f(res['by_reference'][m][k][r]['false_refusal'])}" for r in refs) + " |")
    L.append("")
L += ["## 6. Panels (all must pass), from the same main-run verdicts", "",
      "| panel | kind | joint miss | predicted if independent | joint false refusal | predicted if independent |",
      "|---|---|---|---|---|---|"]
for n, p in panels.items():
    for k in ("supports", "absent"):
        d = p[k]
        L.append(f"| {n} | {k} | {f(d['joint_miss'])} | {d['independence_predicted_miss']} | {f(d['joint_false_refusal'])} | "
                 f"{d['independence_predicted_false_refusal']} |")
L += ["", "### Which model passed each bad item that at least one model passed (True = passed = missed)", "",
      "| item | type | grade | " + " | ".join(SHORT[m] for m in models) + " |", "|---" * (3 + len(models)) + "|"]
for i, row in res["miss_matrix"].items():
    L.append(f"| {i} | {BY_ID[i]['fault']['type']} | {BY_ID[i]['grade']} | " + " | ".join(str(row[SHORT[m]]) for m in models) + " |")
L += ["", "### Good items refused by at least one model (False = refused)", "",
      "| item | " + " | ".join(SHORT[m] for m in models) + " |", "|---" * (1 + len(models)) + "|"]
for i, row in res["refusal_matrix"].items():
    L.append(f"| {i} | " + " | ".join(str(row[SHORT[m]]) for m in models) + " |")
L += ["", "## 7. Paired: Haiku against Sonnet and Opus on the same items (exact McNemar)", "",
      "| comparison | set | n | Haiku only | other only | both | p |", "|---|---|---|---|---|---|---|"]
for name, d in paired.items():
    for s, v in d.items():
        other = [k for k in v if k.endswith("_only") and not k.startswith("haiku")][0]
        L.append(f"| {name} | {s} | {v['n']} | {v['haiku_only']} | {v[other]} | {v['both']} | {v['mcnemar_exact_p']} |")
L += ["", "## 8. Run-to-run agreement on the repeated fifth", "", "| model | agree / n | flips |", "|---|---|---|"]
for m in models:
    a = agree[m]
    L.append(f"| {SHORT[m]} | {a['agree']}/{a['n']} | " + ", ".join(f"{x['id']} ({x['main_ok']}->{x['repeat_ok']})" for x in a["flips"]) + " |")
L += ["", "## 9. Calls, tokens, seconds (from raw envelopes)", "",
      "| model | run | kind | calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches |",
      "|---|---|---|---|---|---|---|---|---|---|---|"]
for m in calls:
    for run in calls[m]:
        for k, c in calls[m][run].items():
            L.append(f"| {SHORT.get(m, m)} | {run} | {k} | {int(c['calls'])} | {int(c['retry_prompts'])} | {int(c['failed'])} | "
                     f"{c['mean_secs']} | {c['mean_input_tokens']} | {c['mean_output_tokens']} | {int(c['credential_login_seen'])} | "
                     f"{int(c['reported_model_matches'])} |")
L += ["", f"Judge calls per model (smoke + main + repeat, retries included): {res['calls_total']}; all: {res['calls_total_all']}. "
      f"Key overlap between model caches: {key_overlap}.", "",
      "## 10. Gate arithmetic (arithmetic on a pilot, not a measurement of pi)", "",
      "q = pi*a / (pi*a + (1-pi)(1-b)); N_max = largest N with 1 - N*q >= 0.99.", "",
      "| judge | kind | a used | a | b | pi=0.02 q / N | pi=0.05 q / N | pi=0.10 q / N |", "|---|---|---|---|---|---|---|---|"]
rows = defaultdict(dict)
for g in gate:
    rows[(g["judge"], g["kind"], g["a"], g["a_value"], g["b"])][g["pi"]] = f"{g['q']} / {g['N_max_for_0.99']}"
for (j, k, w, a, b), d in rows.items():
    L.append(f"| {j} | {k} | {w} | {a} | {b} | {d.get(0.02)} | {d.get(0.05)} | {d.get(0.1)} |")
(ROOT / "TABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L[:12]))
