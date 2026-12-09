"""RESULTS.json and TABLES.md from base.json and faults_results.json (no model call; arithmetic only)."""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
base = json.loads((OUT / "base.json").read_text(encoding="utf-8"))
fr = json.loads((OUT / "faults_results.json").read_text(encoding="utf-8"))
ENTRIES = ["E1", "E2", "E2p", "E3", "E4d", "E4f"]
LABEL = {"E1": "E1 ref.cite (strict)", "E2": "E2 Teaches(quote)", "E2p": "E2p Teaches(paraphrase, no judge)",
         "E3": "E3 check_citations regex", "E4d": "E4 response draft", "E4f": "E4 response file"}
FAULT_ORDER = ["a", "b_next", "b_prev", "c", "d1", "d2", "d3", "e1", "e2", "f1", "f3", "f4", "f5", "g", "h2", "j5",
               "j6", "k7", "k8", "f2", "h1", "i1", "i2", "i3", "i4", "i5", "i6", "i7", "j1", "j2", "j3", "j4", "k1"]


def binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    return min(1.0, sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp
                                 + (n - i) * lq) for i in range(k + 1)))


def cp(k, n):
    """Exact Clopper-Pearson 95% interval, by bisection on the binomial CDF."""
    if n == 0:
        return (None, None)

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: 1 - binom_cdf(k - 1, n, p) < 0.025)
    upper = 1.0 if k == n else solve(lambda p: binom_cdf(k, n, p) > 0.025)
    return (round(lower, 4), round(upper, 4))


def outcome(row, e):
    if e == "E4d":
        x = (row.get("E4") or {}).get("draft")
    elif e == "E4f":
        x = (row.get("E4") or {}).get("file")
    else:
        x = row.get(e)
    return None if x is None else x["outcome"]


def said(row, e):
    x = (row.get("E4") or {}).get("draft" if e == "E4d" else "file") if e in ("E4d", "E4f") else row.get(e)
    return None if x is None else x.get("said")


def bucket(o):
    if o is None:
        return None
    if o.startswith("pass-at-pinpoint"):
        return "pass-at-pinpoint"
    return o


rows = fr["planted"]
res = {"seed": fr["seed"], "seconds": fr.get("seconds"), "base_summary": base["summary"],
       "base_exclusions": fr["base_exclusions"]}

# ---- base: unmodified real candidates
cand = base["items"]
bs = defaultdict(Counter)
for it in cand:
    bs[(it["case"], it["source"])][it["status"]] += 1
    bs[("all", it["source"])][it["status"]] += 1
    bs[("all", "all")][it["status"]] += 1


def fail_cause(it):
    q = it["quote"]
    if q.count('"') >= 2 or q.count("“") >= 1:
        return "several quotations merged into one (quote marks inside)"
    if "�" in q:
        return "replacement character in the quote (OCR or encoding)"
    if "but not at" in it["note"]:
        return "words in the reference, not at the pinpoint"
    return "words not in the reference"


res["base_candidates"] = {f"{a}|{b}": dict(c) for (a, b), c in bs.items()}
res["base_not_verified"] = [{**{k: it[k] for k in ("case", "source", "ref_id", "where", "quote", "status", "note")},
                             "cause_by_code": fail_cause(it) if it["status"] == "failed" else
                             "pinpoint not keyed: whole-document fallback"} for it in cand if it["status"] != "verified"]
res["bases_used"] = fr["bases"]

# ---- main tables
def table(filter_fn, keyfn):
    t = defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        if not filter_fn(r):
            continue
        for e in ENTRIES:
            o = bucket(outcome(r, e))
            if o is None:
                continue
            t[keyfn(r)][e][o] += 1
    return t


def cell(c: Counter, expect):
    n = sum(c.values())
    if expect == "fault":
        k = c["error"]
    else:
        k = c["error"] + c["warning"]
    lo, hi = cp(k, n)
    return {"n": n, "k": k, "rate": round(k / n, 4) if n else None, "ci95": [lo, hi], "outcomes": dict(c)}


expect_of = {}
for r in rows:
    expect_of[r["fault"]] = r["expect"]
main = {}
for scope, flt in (("all", lambda r: True), ("real", lambda r: r["source"] != "built"),
                   ("built", lambda r: r["source"] == "built")):
    t = table(flt, lambda r: r["fault"])
    main[scope] = {f: {e: cell(t[f][e], expect_of[f]) for e in ENTRIES if t[f][e]} for f in FAULT_ORDER if f in t}
res["by_fault"] = main
tc = table(lambda r: True, lambda r: (r["fault"], r["case"]))
res["by_fault_case"] = {f"{f}|{c}": {e: cell(tc[(f, c)][e], expect_of[f]) for e in ENTRIES if tc[(f, c)][e]}
                        for (f, c) in sorted(tc)}
th = table(lambda r: r["fault"] in ("h1", "h2"), lambda r: (r["fault"], r["detail"].split(":")[0]))
res["h_by_form"] = {f"{f}|{form}": {e: cell(th[(f, form)][e], expect_of[f]) for e in ENTRIES if th[(f, form)][e]}
                    for (f, form) in sorted(th)}
# pooled over all fault types that should be caught (each planted item once)
pool = defaultdict(Counter)
for r in rows:
    if r["expect"] != "fault":
        continue
    for e in ENTRIES:
        o = bucket(outcome(r, e))
        if o:
            pool[e][o] += 1
res["pooled_faults"] = {e: cell(pool[e], "fault") for e in ENTRIES}
poolp = defaultdict(Counter)
for r in rows:
    if r["expect"] != "pass":
        continue
    for e in ENTRIES:
        o = bucket(outcome(r, e))
        if o:
            poolp[e][o] += 1
res["pooled_should_pass"] = {e: cell(poolp[e], "pass") for e in ENTRIES}

# ---- misses and false refusals
misses = []
for r in rows:
    if r["expect"] != "fault":
        continue
    for e in ENTRIES:
        o = outcome(r, e)
        if o is not None and o != "error":
            misses.append({"entry": e, "fault": r["fault"], "case": r["case"], "source": r["source"],
                           "ref_id": r["ref_id"], "where": r["where"], "quote": r["quote"], "detail": r["detail"],
                           "base_where": r["base_where"], "base_quote": r["base_quote"], "outcome": o,
                           "library_said": said(r, e)})
res["misses"] = misses
res["miss_counts"] = {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in
                      sorted(Counter((m["entry"], m["fault"], m["outcome"]) for m in misses).items())}
fref = []
for r in rows:
    if r["expect"] != "pass":
        continue
    for e in ENTRIES:
        o = outcome(r, e)
        if o in ("error", "warning", "pass-fallback", "not-extracted", "crash"):
            fref.append({"entry": e, "fault": r["fault"], "case": r["case"], "ref_id": r["ref_id"],
                         "where": r["where"], "quote": r["quote"], "detail": r["detail"], "outcome": o,
                         "library_said": said(r, e)})
res["false_refusals_and_fallbacks"] = fref
crashes = [{"entry": e, "fault": r["fault"], "said": said(r, e)} for r in rows for e in ENTRIES
           if outcome(r, e) == "crash"]
res["crashes"] = crashes
# E4 allowance classes reported by the integrity estimate, by fault
cls = defaultdict(Counter)
for r in rows:
    x = (r.get("E4") or {}).get("file") or {}
    for k, v in (x.get("allowance_classes") or {}).items():
        cls[r["fault"]][k] += v
res["e4_allowance_classes_by_fault"] = {k: dict(v) for k, v in cls.items()}
hs = fr["hinge_smoke"]
hc = defaultdict(Counter)
for p in hs["planted"]:
    hc[p["fault"]][bucket(p["E1"]["outcome"])] += 1
res["hinge_smoke"] = {"program_error": hs["program_error"], "cites": hs["cites"],
                      "bases": hs["bases"], "E1_by_fault": {k: dict(v) for k, v in hc.items()}}
(OUT / "RESULTS_full.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")

# ---- TABLES.md
L = ["# TABLES_full (fresh run at 59e5288; script-made by make_tables.py from base.json and faults_results.json)", "",
     f"Seed {fr['seed']}. Catch = the library's own error (QuoteNotFound, status failed, or a citation error code "
     f"in the response check beyond the unplanted control). For should-pass rows the rate is the false-refusal "
     f"rate (error or warning). 95% intervals exact (Clopper-Pearson). E4 draft counts a warning as not caught "
     f"in the fault rows; warnings are shown in the outcome columns.", ""]
L += ["## 1. Unmodified real candidates, status today (RESULTS.json: base_candidates)", "",
      "| case | source | verified (at pinpoint) | found (fallback) | failed | n |", "|---|---|---|---|---|---|"]
for (a, b), c in sorted(bs.items()):
    n = sum(c.values())
    L.append(f"| {a} | {b} | {c['verified']} | {c['found']} | {c['failed']} | {n} |")
L += ["", "Real candidates not verified, cause assigned by code (RESULTS.json: base_not_verified):", ""]
for k, v in Counter((x["source"], x["status"], x["cause_by_code"]) for x in res["base_not_verified"]).most_common():
    L.append(f"- {k[0]} / {k[1]} / {k[2]}: {v}")
L += ["", "Base items used for faults (RESULTS.json: base_exclusions):", ""]
for c, x in fr["base_exclusions"].items():
    L.append(f"- {c}: {x['real_candidates']} real candidates; usable real {x['usable_real']}; built {x['built']}; "
             f"excluded {x['excluded']}")


def fmt(cl):
    if not cl:
        return ""
    lo, hi = cl["ci95"]
    return f"{cl['k']}/{cl['n']} = {cl['rate']:.2f} [{lo:.2f}, {hi:.2f}]"


def oc(cl):
    o = cl["outcomes"] if cl else {}
    short = {"error": "err", "warning": "warn", "pass-at-pinpoint": "pin", "pass-fallback": "fallback",
             "not-extracted": "notext", "not-judged": "nj", "crash": "crash", "unchecked": "unch"}
    return " ".join(f"{short.get(k, k)} {v}" for k, v in sorted(o.items()))


for scope in ("all", "real", "built"):
    L += ["", f"## 2{'abc'[['all', 'real', 'built'].index(scope)]}. Catch rate by fault type x entry point, "
              f"{scope} bases (RESULTS.json: by_fault.{scope})", "",
          "| fault | expect | " + " | ".join(LABEL[e] for e in ENTRIES) + " |",
          "|---|---|" + "---|" * len(ENTRIES)]
    for f, d in main[scope].items():
        L.append(f"| {f} | {expect_of[f]} | " + " | ".join(fmt(d.get(e)) for e in ENTRIES) + " |")
L += ["", "## 3. Outcome counts by fault x entry point, all bases (pin = passed at the pinpoint; fallback = passed "
          "with the pinpoint not checked; notext = regex did not extract; nj = not judged)", "",
      "| fault | " + " | ".join(ENTRIES) + " |", "|---|" + "---|" * len(ENTRIES)]
for f, d in main["all"].items():
    L.append(f"| {f} | " + " | ".join(oc(d.get(e)) for e in ENTRIES) + " |")
L += ["", "## 4. Pooled (RESULTS.json: pooled_faults, pooled_should_pass)", "",
      "| entry | faults caught | should-pass refused (err+warn) |", "|---|---|---|"]
for e in ENTRIES:
    L.append(f"| {LABEL[e]} | {fmt(res['pooled_faults'][e])} ({oc(res['pooled_faults'][e])}) | "
             f"{fmt(res['pooled_should_pass'][e])} ({oc(res['pooled_should_pass'][e])}) |")
L += ["", "## 5. By fault x case, E1 and E4 file (RESULTS.json: by_fault_case)", "",
      "| fault | case | E1 | E4 file |", "|---|---|---|---|"]
for k, d in res["by_fault_case"].items():
    f, c = k.split("|")
    L.append(f"| {f} | {c} | {fmt(d.get('E1'))} | {fmt(d.get('E4f'))} |")
L += ["", "## 6. Unkeyable pinpoint forms (h1 right place, h2 wrong place) (RESULTS.json: h_by_form)", "",
      "| fault | form | E1 outcomes | E4 draft outcomes | E4 file outcomes | E3 outcomes |", "|---|---|---|---|---|---|"]
for k, d in res["h_by_form"].items():
    f, form = k.split("|")
    L.append(f"| {f} | {form} | {oc(d.get('E1'))} | {oc(d.get('E4d'))} | {oc(d.get('E4f'))} | {oc(d.get('E3'))} |")
L += ["", "## 7. Miss counts (entry | fault | outcome) (RESULTS.json: miss_counts; every miss in misses)", ""]
for k, v in res["miss_counts"].items():
    L.append(f"- {k}: {v}")
L += ["", "## 8. E4 integrity allowance classes seen, by fault (file level)", ""]
for k, v in res["e4_allowance_classes_by_fault"].items():
    L.append(f"- {k}: {v}")
L += ["", f"## 9. Hinge smoke test (fictional; E1 only): program error {hs['program_error']}; "
          f"{len(hs['bases'])} cites", ""]
for k, v in res["hinge_smoke"]["E1_by_fault"].items():
    L.append(f"- {k}: {v}")
L += ["", f"Crashes: {len(crashes)}."]
(OUT / "TABLES_full.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("ok", len(rows), "planted;", len(misses), "misses;", len(fref), "false refusals/fallbacks")
