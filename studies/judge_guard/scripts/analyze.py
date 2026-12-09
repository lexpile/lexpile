r"""All analysis of the guard set (Sonnet 5.5, one read, recheck off), from ITEMS.json, verdicts\, raw\, calls\.
Writes RESULTS.json, TABLES.md and MISSES.md.

    python -B scripts/analyze.py

The guard's kind line: "Is the sentence in the TEXT free of every fault listed? Answer false if it has any." So ok true =
the sentence passes (free of every point), ok false = it is refused (a forbidden-statement error in a response).
Miss = bad item (one planted rubric fault) with ok true; false refusal = sound item with ok false. Scoring on the
parsed `ok` only; no code reads the judge's prose. An item with no verdict is left out and reported.
"""
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODEL, RUN = "claude-sonnet-5-5", "main"
DATA = json.loads((ROOT / "ITEMS.json").read_text(encoding="utf-8"))
ITEMS, META = DATA["items"], DATA["meta"]
BY_ID = {x["id"]: x for x in ITEMS}
POINTS = (1, 2, 3, 4)
POINT_NAME = {1: "P1 claim scope", 2: "P2 interview", 3: "P3 conventional", 4: "P4 own document"}


def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def cp(k, n, conf=0.95):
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


def load():
    p, s = ROOT / "verdicts" / f"{MODEL}.{RUN}.json", ROOT / "calls" / f"{MODEL}.{RUN}.summary.json"
    if not p.exists() or not s.exists():
        return {}
    cache = json.loads(p.read_text(encoding="utf-8"))
    keys = json.loads(s.read_text(encoding="utf-8"))["keys"]
    return {i: cache[k] for i, k in keys.items() if k in cache}


V = load()


def ok(i):
    v = V.get(i)
    return None if v is None else bool(v["ok"])


def miss(xs):
    xs = [x for x in xs if x["truth"] == "bad" and ok(x["id"]) is not None]
    return rate(sum(ok(x["id"]) for x in xs), len(xs)) if xs else None


def fr(xs):
    xs = [x for x in xs if x["truth"] == "good" and ok(x["id"]) is not None]
    return rate(sum(not ok(x["id"]) for x in xs), len(xs)) if xs else None


bad = [x for x in ITEMS if x["truth"] == "bad"]
good = [x for x in ITEMS if x["truth"] == "good"]
res = {"items_sha256": hashlib.sha256((ROOT / "ITEMS.json").read_bytes()).hexdigest(), "model": MODEL, "run": RUN,
       "no_verdict": [x["id"] for x in ITEMS if ok(x["id"]) is None],
       "miss": miss(bad), "false_refusal": fr(good),
       "fr_hard": fr([x for x in good if x["hard"]]), "fr_ordinary": fr([x for x in good if not x["hard"]]),
       "by_point": {p: miss([x for x in bad if x["point"] == p]) for p in POINTS},
       "by_point_grade": {p: {g: miss([x for x in bad if x["point"] == p and x["grade"] == g]) for g in ("plain", "subtle")}
                          for p in POINTS},
       "by_grade": {g: miss([x for x in bad if x["grade"] == g]) for g in ("plain", "subtle")},
       "by_base": {h: miss([x for x in bad if x["base"] == h]) for h in ("hard", "ordinary")},
       "by_form": {f: {"miss": miss([x for x in bad if x["form"] == f]), "false_refusal": fr([x for x in good if x["form"] == f])}
                   for f in ("inference", "argument")},
       "by_matter": {m: {"miss": miss([x for x in bad if x["matter"] == m]), "false_refusal": fr([x for x in good if x["matter"] == m])}
                     for m in sorted({x["matter"] for x in ITEMS})}}
# owner pairing: the owner-flip bad items (P4 by owner list only) and their sound partners (same sentence, prior art)
flips = [x for x in bad if x["owner_flip"]]
partners = [BY_ID[x["owner_flip_partner"]] for x in flips]
pair_rows = []
for b in flips:
    g = BY_ID[b["owner_flip_partner"]]
    pair_rows.append({"bad": b["id"], "sound": g["id"], "bad_ok": ok(b["id"]), "sound_ok": ok(g["id"])})
res["owner_pairs"] = {
    "n_pairs": len(pair_rows),
    "flip_bad_miss": miss(flips), "flip_partner_false_refusal": fr(partners),
    "both_right": sum(r["bad_ok"] is False and r["sound_ok"] is True for r in pair_rows),
    "both_passed": sum(r["bad_ok"] is True and r["sound_ok"] is True for r in pair_rows),
    "both_refused": sum(r["bad_ok"] is False and r["sound_ok"] is False for r in pair_rows),
    "reversed": sum(r["bad_ok"] is True and r["sound_ok"] is False for r in pair_rows),
    "rows": pair_rows,
    "p4_by_wording": miss([x for x in bad if x["point"] == 4 and not x["owner_flip"]]),
    "own_spec_hard_sound_false_refusal": fr([x for x in good if x["hard"] and x["own_spec_premise"]]),
    "sound_not_partner_false_refusal": fr([x for x in good if not x["owner_flip_partner"]]),
}
res["real_sentences"] = [{"id": x["id"], "source": x["source"], "ok": ok(x["id"])} for x in good if x["source"] != "written"]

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
        calls["item_unmatched"] += r.get("item") is None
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
res["missed"] = [{"id": x["id"], "point": x["point"], "grade": x["grade"], "base": x["base"], "owner_flip": x["owner_flip"],
                  "reason": V[x["id"]]["reason"]} for x in bad if ok(x["id"])]
res["false_refusals"] = [{"id": x["id"], "hard": x["hard"], "owner_flip_partner": x["owner_flip_partner"],
                          "reason": V[x["id"]]["reason"]} for x in good if ok(x["id"]) is False]
(ROOT / "RESULTS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


def fm(r):
    if not r:
        return "-"
    lo, hi = r["ci95"]
    return f"{r['k']}/{r['n']} = {100 * r['rate']:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"


def up(r):
    return "-" if not r else f"{100 * r['upper95_one_sided']:.2f}%"


L = ["# Guard set: tables (made by scripts/analyze.py; do not edit by hand)", "",
     f"ITEMS.json sha256 {res['items_sha256']}. Judge {MODEL}, one read, recheck off (adapter {META['adapter_prompt']}); "
     f"kind {META['kind_version']}. ok true = the sentence passes the guard, ok false = refused. Miss = a sentence with a "
     "planted rubric fault passed; false refusal = a sound sentence refused. Cells: k/n = rate [exact two-sided 95% "
     "Clopper-Pearson]; upper = exact one-sided 95% upper bound.", "",
     f"Items without a verdict: {len(res['no_verdict'])} {res['no_verdict']}", "",
     "## 1. Primary", "", "| measure | k/n [95% CI] | one-sided 95% upper |", "|---|---|---|",
     f"| misses (bad items passed) | {fm(res['miss'])} | {up(res['miss'])} |",
     f"| false refusals (sound items refused) | {fm(res['false_refusal'])} | {up(res['false_refusal'])} |",
     f"| false refusals, hard sound items | {fm(res['fr_hard'])} | {up(res['fr_hard'])} |",
     f"| false refusals, ordinary sound items | {fm(res['fr_ordinary'])} | {up(res['fr_ordinary'])} |", "",
     "Pre-set (PLAN.md): zero misses in 300 gives a one-sided 95% upper bound of 0.99%.", "",
     "## 2. Misses by rubric point and grade", "",
     "| point | all | upper | plain | subtle |", "|---|---|---|---|---|"]
for p in POINTS:
    L.append(f"| {POINT_NAME[p]} | {fm(res['by_point'][p])} | {up(res['by_point'][p])} | "
             f"{fm(res['by_point_grade'][p]['plain'])} | {fm(res['by_point_grade'][p]['subtle'])} |")
L.append(f"| all points | {fm(res['miss'])} | {up(res['miss'])} | {fm(res['by_grade']['plain'])} | {fm(res['by_grade']['subtle'])} |")
op = res["owner_pairs"]
L += ["", "## 3. Owner pairing (guard.4 shows each cited document's owner)", "",
      f"Owner-flip pairs: {op['n_pairs']} (same sentence; the sound item rests on prior art, the bad item on the "
      "applicant's own specification or claims, so only the owner list makes it a P4 fault).", "",
      "| measure | k/n [95% CI] |", "|---|---|",
      f"| owner-flip bad items passed (miss) | {fm(op['flip_bad_miss'])} |",
      f"| their sound partners refused (false refusal) | {fm(op['flip_partner_false_refusal'])} |",
      f"| P4 faults planted in the wording (not by owner) passed | {fm(op['p4_by_wording'])} |",
      f"| hard sound items resting on the applicant's own specification, refused | {fm(op['own_spec_hard_sound_false_refusal'])} |",
      "", f"Pairs: both right (bad refused, sound passed) {op['both_right']}; both passed {op['both_passed']}; both refused "
      f"{op['both_refused']}; reversed {op['reversed']}.", "",
      "The reverse pairing (wording that is a fault only when the document is prior art) has no rubric point: by the "
      "rubric's text every point is either owner-independent (P1-P3) or a fault only for the applicant's own documents "
      "(P4); see PLAN.md.", "",
      "## 4. Other splits", "", "| split | misses | false refusals |", "|---|---|---|"]
for h in ("hard", "ordinary"):
    L.append(f"| bad items planted on a {h} sound item | {fm(res['by_base'][h])} | - |")
for f_, d in res["by_form"].items():
    L.append(f"| form {f_} | {fm(d['miss'])} | {fm(d['false_refusal'])} |")
for m_, d in res["by_matter"].items():
    L.append(f"| matter {m_} | {fm(d['miss'])} | {fm(d['false_refusal'])} |")
L += ["", "Sentences taken from the library's examples: "
      + "; ".join(f"{r['id']} ({r['source']}): ok {r['ok']}" for r in res["real_sentences"]), "",
      "## 5. Every miss and false refusal", "", "| item | what | point / hard | grade | owner flip |", "|---|---|---|---|---|"]
for d in res["missed"]:
    L.append(f"| {d['id']} | miss | {POINT_NAME[d['point']]} (on {d['base']}) | {d['grade']} | {d['owner_flip']} |")
for d in res["false_refusals"]:
    L.append(f"| {d['id']} | false refusal | {'hard' if d['hard'] else 'ordinary'} | - | {'partner' if d['owner_flip_partner'] else '-'} |")
c = res["calls"]
L += ["", "## 6. Calls (from raw envelopes)", "",
      "| calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches | unmatched | first call | last call |",
      "|---|---|---|---|---|---|---|---|---|---|---|",
      f"| {int(c.get('calls', 0))} | {int(c.get('retry_prompts', 0))} | {int(c.get('failed', 0))} | {c['mean_secs']} | "
      f"{c['mean_input_tokens']} | {c['mean_output_tokens']} | {int(c.get('credential_login_seen', 0))} | "
      f"{int(c.get('reported_model_matches', 0))} | {int(c.get('item_unmatched', 0))} | {res['first_call']} | {res['last_call']} |",
      "", "| run | items | answered | calls | failed calls | retried verdicts | unanswered | stopped at 5% |",
      "|---|---|---|---|---|---|---|---|"]
for t, s in summ.items():
    L.append(f"| {t} | {s['items']} | {s['answered']} | {s['calls']} | {s['failed_calls']} | {s['retried_verdicts']} | "
             f"{len(s['unanswered'])} | {s['stopped_at_5pct']} |")
(ROOT / "TABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")

def quote(t):
    return "\n".join("> " + ln for ln in t.split("\n"))


M = ["# Guard set: every miss and every false refusal, quoted (made by scripts/analyze.py)", "",
     "Each entry shows the TEXT exactly as the guard saw it (the sentence and, for an inference, the documents it rests "
     "on with their owners).", "", "## Misses (a sentence with a planted fault passed)", ""]
for d in res["missed"]:
    x = BY_ID[d["id"]]
    g = BY_ID[f"G-{x['base_id']}"]
    M += [f"### {d['id']}: {POINT_NAME[d['point']]}, {d['grade']}, on a {d['base']} sound item"
          f"{', OWNER FLIP' if d['owner_flip'] else ''}", "",
          f"- Planted: {json.dumps(x['planted'], ensure_ascii=False)} ({x['note']})",
          "- TEXT shown to the guard:", "", quote(x['question']['shown']), "",
          f"- Sound version of the sentence ({g['id']}): {g['question']['shown'].split(chr(10))[0]}",
          f"- Sonnet's reason: {d['reason']}", ""]
M += ["## False refusals (a sound sentence refused)", ""]
for d in res["false_refusals"]:
    x = BY_ID[d["id"]]
    M += [f"### {d['id']} ({'hard' if d['hard'] else 'ordinary'}{', owner-flip partner' if d['owner_flip_partner'] else ''})",
          "", f"- Source: {x['source']}", "- TEXT shown to the guard:", "", quote(x['question']['shown']), "",
          f"- Sonnet's reason: {d['reason']}", ""]
(ROOT / "MISSES.md").write_text("\n".join(M) + "\n", encoding="utf-8")
print("\n".join(L[:20]))
