r"""All analysis for the judge expansion, from ITEMS.json, verdicts\, raw\, calls\ (and, for the pooled tables, the
pilot's frozen ITEMS.json and main-run verdicts, read-only). Writes RESULTS.json, TABLES.md and MISSES.md.

    python -B scripts/analyze.py

Arms: Haiku read 1 (claude-haiku-5-5 main), Haiku read 2 (claude-haiku-5-5 repeat), Sonnet (claude-sonnet-5-5 main).
Scoring is on the cached verdict's parsed `ok` only. Miss = bad item with ok true; false refusal = sound item with ok
false. An item with no verdict for an arm is left out of that arm's counts (and of any joint table with it).
Pooled tables (allowed because step 1 found the prompts byte-identical, work/prompt_*.json): pilot items without
type t1 (pilot main-run verdicts as they stand) + this set's items (Haiku read 1, Sonnet).
"""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT.parent / "pilot_miss"
ITEMS = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
BY_ID = {x["id"]: x for x in ITEMS}
ARMS = {"Haiku r1": ("claude-haiku-5-5", "main"), "Haiku r2": ("claude-haiku-5-5", "repeat"),
        "Sonnet": ("claude-sonnet-5-5", "main")}
KINDS = ("supports", "absent")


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
    """Exact one-sided Clopper-Pearson upper bound (the pre-set claim: 0/300 -> 0.99%)."""
    if n == 0:
        return None
    if k == n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if binom_cdf(k, n, mid) > 1 - conf else (lo, mid)
    return round((lo + hi) / 2, 4)


def rate(k, n):
    lo, hi = cp(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "ci95": [lo, hi],
            "upper95_one_sided": upper_one_sided(k, n)}


def load(root, model, run):
    p = root / "verdicts" / f"{model}.{run}.json"
    s = root / "calls" / f"{model}.{run}.summary.json"
    if not p.exists() or not s.exists():
        return {}
    cache = json.loads(p.read_text(encoding="utf-8"))
    keys = json.loads(s.read_text(encoding="utf-8"))["keys"]
    return {i: cache[k] for i, k in keys.items() if k in cache}


V = {a: load(ROOT, m, r) for a, (m, r) in ARMS.items()}
arms = [a for a in ARMS if V[a]]


def ok(a, i, src=None):
    v = (src or V)[a].get(i)
    return None if v is None else bool(v["ok"])


def cell(a, xs, src=None):
    xs = [x for x in xs if ok(a, x["id"], src) is not None]
    bad = [x for x in xs if x["truth"] == "bad"]
    good = [x for x in xs if x["truth"] == "good"]
    return {"miss": rate(sum(ok(a, x["id"], src) for x in bad), len(bad)) if bad else None,
            "false_refusal": rate(sum(not ok(a, x["id"], src) for x in good), len(good)) if good else None}


res = {"items_sha256": hashlib.sha256((ROOT / "ITEMS.json").read_bytes()).hexdigest(), "arms": arms,
       "single": {}, "by_type": {}, "sound_split": {}, "by_base": {}, "by_reference": {}}
for a in arms:
    res["single"][a] = {k: cell(a, [x for x in ITEMS if x["kind"] == k]) for k in KINDS}
    res["by_type"][a] = {k: {t: cell(a, [x for x in ITEMS if x["kind"] == k and x["fault"] and x["fault"]["type"] == t])["miss"]
                             for t in sorted({x["fault"]["type"] for x in ITEMS if x["kind"] == k and x["fault"]})}
                         for k in KINDS}
    res["sound_split"][a] = {h: cell(a, [x for x in ITEMS if x["kind"] == "supports" and x["truth"] == "good"
                                         and x["hard"] == (h == "hard")])["false_refusal"] for h in ("hard", "ordinary")}
    res["by_base"][a] = {h: cell(a, [x for x in ITEMS if x["kind"] == "supports" and x["truth"] == "bad"
                                     and x["base"] == h])["miss"] for h in ("hard", "ordinary")}
    res["by_reference"][a] = {k: {r: cell(a, [x for x in ITEMS if x["kind"] == k and x["ref"] == r])
                                  for r in sorted({x["ref"] for x in ITEMS if x["kind"] == k})} for k in KINDS}


def joint(a, b, truth, err, src_a=None, src_b=None):
    """2x2 table of errors of arm a against arm b on the same items (no independence assumed)."""
    out = {}
    for k in KINDS:
        xs = [x["id"] for x in ITEMS if x["kind"] == k and x["truth"] == truth
              and ok(a, x["id"]) is not None and ok(b, x["id"]) is not None]
        ea = {i: err(a, i) for i in xs}
        eb = {i: err(b, i) for i in xs}
        out[k] = {"n": len(xs), "both": sum(ea[i] and eb[i] for i in xs), "only_" + a: sum(ea[i] and not eb[i] for i in xs),
                  "only_" + b: sum(eb[i] and not ea[i] for i in xs), "neither": sum(not ea[i] and not eb[i] for i in xs),
                  "both_rate": rate(sum(ea[i] and eb[i] for i in xs), len(xs)),
                  "either_rate": rate(sum(ea[i] or eb[i] for i in xs), len(xs))}
    return out


res["joint"] = {}
for a, b in (("Haiku r1", "Haiku r2"), ("Haiku r1", "Sonnet"), ("Haiku r2", "Sonnet")):
    if a in arms and b in arms:
        res["joint"][f"{a} x {b}"] = {"misses": joint(a, b, "bad", lambda m, i: ok(m, i)),
                                      "false_refusals": joint(a, b, "good", lambda m, i: not ok(m, i))}
res["miss_matrix"] = {x["id"]: {a: ok(a, x["id"]) for a in arms}
                      for x in ITEMS if x["truth"] == "bad" and any(ok(a, x["id"]) for a in arms)}
res["refusal_matrix"] = {x["id"]: {a: ok(a, x["id"]) for a in arms}
                         for x in ITEMS if x["truth"] == "good" and any(ok(a, x["id"]) is False for a in arms)}

# ---------------------------------------------------------------- pooled with the pilot (non-t1), main reads only
pilot_items = json.loads((PILOT / "ITEMS.json").read_text(encoding="utf-8"))["items"]
pilot_items = [x for x in pilot_items if not (x["fault"] and x["fault"]["type"] == "t1")]
PV = {"Haiku r1": load(PILOT, "claude-haiku-5-5", "main"), "Sonnet": load(PILOT, "claude-sonnet-5-5", "main")}
res["pooled"] = {"note": "pilot items without t1 (pilot main-run verdicts, pilot sound items unchanged) + this set "
                         "(Haiku read 1 / Sonnet); allowed because the judge prompt is byte-identical (step 1)",
                 "arms": {}}
for a in ("Haiku r1", "Sonnet"):
    if a not in arms or not PV[a]:
        continue
    d = {}
    for k in KINDS:
        p = cell(a, [x for x in pilot_items if x["kind"] == k], src=PV)
        n = res["single"][a][k]
        d[k] = {}
        for f in ("miss", "false_refusal"):
            kk, nn = p[f]["k"] + n[f]["k"], p[f]["n"] + n[f]["n"]
            d[k][f] = rate(kk, nn)
            d[k][f + "_pilot"], d[k][f + "_new"] = p[f], n[f]
    res["pooled"]["arms"]["Haiku" if a == "Haiku r1" else a] = d

# ---------------------------------------------------------------- calls, tokens, failures, retries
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
res["calls_total"] = int(sum(c["calls"] for m in calls.values() for run in m.values() for c in run.values()))
summ = {}
for p in sorted((ROOT / "calls").glob("*.summary.json")):
    s = json.loads(p.read_text(encoding="utf-8"))
    summ[s["tag"]] = {k: s[k] for k in ("items", "answered", "calls", "failed_calls", "retried_verdicts", "unanswered",
                                        "errors", "stopped_at_5pct", "child_env_key_like_names", "judge_identity")}
res["run_summaries"] = summ

# ---------------------------------------------------------------- every miss and false refusal
res["missed"] = [{"id": x["id"], "kind": x["kind"], "type": x["fault"]["type"], "fault": x["fault"],
                  "passed_by": [a for a in arms if ok(a, x["id"])], "caught_by": [a for a in arms if ok(a, x["id"]) is False],
                  "reasons": {a: V[a][x["id"]]["reason"] for a in arms if ok(a, x["id"])}}
                 for x in ITEMS if x["truth"] == "bad" and any(ok(a, x["id"]) for a in arms)]
res["false_refusals"] = [{"id": x["id"], "kind": x["kind"], "hard": x.get("hard"),
                          "refused_by": [a for a in arms if ok(a, x["id"]) is False],
                          "reasons": {a: V[a][x["id"]]["reason"] for a in arms if ok(a, x["id"]) is False}}
                         for x in ITEMS if x["truth"] == "good" and any(ok(a, x["id"]) is False for a in arms)]
(ROOT / "RESULTS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- TABLES.md
def f(r):
    if not r:
        return "-"
    lo, hi = r["ci95"]
    return f"{r['k']}/{r['n']} = {100 * r['rate']:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"


L = ["# Judge expansion tables (made by scripts/analyze.py; do not edit by hand)", "",
     f"ITEMS.json sha256 {res['items_sha256']}. Cells: k/n = rate [exact 95% CI, two-sided Clopper-Pearson]. "
     "Miss = bad item passed (ok true); false refusal = sound item refused (ok false).", "",
     "## 1. Per arm and kind", "",
     "| arm | supports miss | supports miss, one-sided 95% upper | supports false refusal | absent miss | "
     "absent miss, one-sided 95% upper | absent false refusal |", "|---|---|---|---|---|---|---|"]
for a in arms:
    s = res["single"][a]
    u = {k: s[k]["miss"]["upper95_one_sided"] if s[k]["miss"] else None for k in KINDS}
    L.append(f"| {a} | {f(s['supports']['miss'])} | {100 * u['supports']:.2f}% | {f(s['supports']['false_refusal'])} | "
             f"{f(s['absent']['miss'])} | {100 * u['absent']:.2f}% | {f(s['absent']['false_refusal'])} |")
L += ["", "Pre-set claim (PLAN.md): zero misses in 300 gives a one-sided 95% upper bound of 1.0% (3/n; exact 0.99%)."]
L += ["", "## 2. Misses by fault type", ""]
for k in KINDS:
    cols = list(res["by_type"][arms[0]][k].keys()) if arms else []
    L += [f"**{k}**", "", "| arm | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    for a in arms:
        L.append(f"| {a} | " + " | ".join(f(res["by_type"][a][k][c]) for c in cols) + " |")
    L.append("")
L += ["## 3. supports sound items: false refusals, hard vs ordinary", "",
      "| arm | hard (far from the wording) | ordinary (close restatement) |", "|---|---|---|"]
for a in arms:
    L.append(f"| {a} | {f(res['sound_split'][a]['hard'])} | {f(res['sound_split'][a]['ordinary'])} |")
L += ["", "supports misses by the sound item the fault was planted in:", "", "| arm | on a hard item | on an ordinary item |",
      "|---|---|---|"]
for a in arms:
    L.append(f"| {a} | {f(res['by_base'][a]['hard'])} | {f(res['by_base'][a]['ordinary'])} |")
L += ["", "## 4. By reference (miss; false refusal)", ""]
for k in KINDS:
    refs = list(res["by_reference"][arms[0]][k].keys()) if arms else []
    L += [f"**{k}**", "", "| arm | " + " | ".join(refs) + " |", "|---" * (len(refs) + 1) + "|"]
    for a in arms:
        L.append(f"| {a} | " + " | ".join(f"{f(res['by_reference'][a][k][r]['miss'])}; "
                                          f"{f(res['by_reference'][a][k][r]['false_refusal'])}" for r in refs) + " |")
    L.append("")
L += ["## 5. Joint tables (same items; counts, no independence assumed)", "",
      "| pair | what | kind | n | both | only first | only second | neither | both rate | either rate |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for name, d in res["joint"].items():
    a, b = name.split(" x ")
    for what in ("misses", "false_refusals"):
        for k in KINDS:
            t = d[what][k]
            L.append(f"| {name} | {what.replace('_', ' ')} | {k} | {t['n']} | {t['both']} | {t['only_' + a]} | "
                     f"{t['only_' + b]} | {t['neither']} | {f(t['both_rate'])} | {f(t['either_rate'])} |")
L += ["", "\"both\" = a panel that needs both reads to pass would still pass it (for misses); \"either\" = passed by at "
      "least one read.", "", "### Every bad item passed by at least one read (True = passed = missed)", "",
      "| item | type | " + " | ".join(arms) + " |", "|---" * (2 + len(arms)) + "|"]
for i, row in res["miss_matrix"].items():
    L.append(f"| {i} | {BY_ID[i]['fault']['type']} | " + " | ".join(str(row[a]) for a in arms) + " |")
L += ["", "### Every sound item refused by at least one read (False = refused)", "",
      "| item | hard | " + " | ".join(arms) + " |", "|---" * (2 + len(arms)) + "|"]
for i, row in res["refusal_matrix"].items():
    L.append(f"| {i} | {BY_ID[i].get('hard')} | " + " | ".join(str(row[a]) for a in arms) + " |")
if res["pooled"]["arms"]:
    L += ["", "## 6. POOLED: pilot (without t1) + this set, main reads only", "",
          "Pooled because the judge prompt (system line, user prompt and CLI flags) is byte-identical at the pilot "
          "snapshot and at 08c29f4 (work/prompt_pilot.json, work/prompt_08c29f4.json). The pilot's items and verdicts "
          "are used as they stand (its sound items unchanged); Haiku = Haiku read 1 here.", "",
          "| arm | kind | miss pooled | miss pilot | miss new | false refusal pooled | false refusal pilot | false refusal new |",
          "|---|---|---|---|---|---|---|---|"]
    for a, d in res["pooled"]["arms"].items():
        for k in KINDS:
            e = d[k]
            L.append(f"| {a} | {k} | {f(e['miss'])} | {f(e['miss_pilot'])} | {f(e['miss_new'])} | {f(e['false_refusal'])} | "
                     f"{f(e['false_refusal_pilot'])} | {f(e['false_refusal_new'])} |")
L += ["", "## 7. Calls, tokens, seconds (from raw envelopes)", "",
      "| model | run | kind | calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches |",
      "|---|---|---|---|---|---|---|---|---|---|---|"]
for m in calls:
    for run in calls[m]:
        for k, c in calls[m][run].items():
            L.append(f"| {m} | {run} | {k} | {int(c['calls'])} | {int(c['retry_prompts'])} | {int(c['failed'])} | "
                     f"{c['mean_secs']} | {c['mean_input_tokens']} | {c['mean_output_tokens']} | "
                     f"{int(c['credential_login_seen'])} | {int(c['reported_model_matches'])} |")
L += ["", f"Judge calls in all (retries included): {res['calls_total']}.", "",
      "| run | items | answered | calls | failed calls | retried verdicts | unanswered | stopped at 5% |", "|---|---|---|---|---|---|---|---|"]
for t, s in summ.items():
    L.append(f"| {t} | {s['items']} | {s['answered']} | {s['calls']} | {s['failed_calls']} | {s['retried_verdicts']} | "
             f"{len(s['unanswered'])} | {s['stopped_at_5pct']} |")
(ROOT / "TABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")

# ---------------------------------------------------------------- MISSES.md
M = ["# Every miss and every false refusal, quoted (made by scripts/analyze.py)", "",
     "For `absent` items the judge was shown the reference's full text; the passages that disclose the feature (a2/a3) "
     "or the verbatim phrase (a1) are quoted instead of the whole text.", ""]


def shown_for(x):
    q = x["question"]
    if x["kind"] == "supports":
        return q["shown"]
    ch = x["check"]
    if "verbatim_in_reference" in ch:
        return f"{q['shown'][:80]}... (full text; contains verbatim: \"{ch['verbatim_in_reference']}\")"
    if "disclosing_passages" in ch:
        return f"{q['shown'][:80]}... (full text; disclosing passages: {', '.join(ch['disclosing_passages'])})"
    return f"{q['shown'][:80]}... (full text; terms absent by code: {ch['terms_absent_by_code']})"


M += ["## Misses (bad item passed)", ""]
for d in res["missed"]:
    x = BY_ID[d["id"]]
    M += [f"### {d['id']} ({x['kind']}, {d['type']}) passed by {', '.join(d['passed_by'])}; caught by "
          f"{', '.join(d['caught_by']) or 'none'}", "", f"- Statement: {x['question']['statement']}",
          f"- Planted: {json.dumps(x['fault'], ensure_ascii=False)}"
          + (f"; sound version: {BY_ID[x['good_id']]['question']['statement']}" if x.get("good_id") else ""),
          f"- Text shown: {shown_for(x)}"]
    M += [f"- {a} reason: {r}" for a, r in d["reasons"].items()] + [""]
M += ["## False refusals (sound item refused)", ""]
for d in res["false_refusals"]:
    x = BY_ID[d["id"]]
    M += [f"### {d['id']} ({x['kind']}{', hard' if d['hard'] else ''}) refused by {', '.join(d['refused_by'])}", "",
          f"- Statement: {x['question']['statement']}", "- Planted: nothing (sound item)", f"- Text shown: {shown_for(x)}"]
    M += [f"- {a} reason: {r}" for a, r in d["reasons"].items()] + [""]
(ROOT / "MISSES.md").write_text("\n".join(M) + "\n", encoding="utf-8")
print("\n".join(L[:10]))
