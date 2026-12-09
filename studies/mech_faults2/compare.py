"""TABLES.md and RESULTS.json: first run (..\\mech_faults) vs this commit (replay and fresh). Arithmetic only."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
OLDDIR = OUT.parent / "mech_faults"
J = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
old_fr, old_base = J(OLDDIR / "faults_results.json"), J(OLDDIR / "base.json")
rep = J(OUT / "replay_results.json")
new_fr, new_base = J(OUT / "faults_results.json"), J(OUT / "base.json")
version = re.search(r'__version__ = "([^"]+)"', (OUT / "snap/src/patents/__init__.py").read_text(encoding="utf-8"))[1]
COMMIT = "59e5288b7eb29e8d1446912299c9f57571f61783"
ENTRIES = ["E1", "E2", "E3", "E4d", "E4f"]
FAULTS = ["a", "b_next", "b_prev", "c", "d1", "d2", "d3", "e1", "e2", "f1", "f3", "f4", "f5", "g", "h2", "j5", "j6",
          "k7", "k8"]
PASSES = ["f2", "h1", "i1", "i2", "i3", "i4", "i5", "i6", "i7", "j1", "j2", "j3", "j4", "k1"]


def outcome(row, e):
    if e in ("E4d", "E4f"):
        x = (row.get("E4") or {}).get("draft" if e == "E4d" else "file")
    else:
        x = row.get(e)
    return None if x is None else x["outcome"]


def said(row, e):
    x = (row.get("E4") or {}).get("draft" if e == "E4d" else "file") if e in ("E4d", "E4f") else row.get(e)
    return None if x is None else x.get("said")


def hit(row, e):
    o = outcome(row, e)
    if o is None:
        return None
    return o == "error" if row["expect"] == "fault" else o in ("error", "warning")


def kn(rows, f, e):
    xs = [hit(r, e) for r in rows if r["fault"] == f]
    xs = [x for x in xs if x is not None]
    return {"k": sum(xs), "n": len(xs)}


def fb(rows, f, e="E1"):
    return sum(1 for r in rows if r["fault"] == f and outcome(r, e) == "pass-fallback")


def s(c):
    return f"{c['k']}/{c['n']}" if c["n"] else "-"


def key(r):
    return (r["base"], r["fault"], r["ref_id"], r["where"], r["quote"])


old_rows = old_fr["planted"]
new_rows = rep["planted"]
assert [key(r) for r in old_rows] == [key(r) for r in new_rows], "replay is not the same planted set"
common_ids = {b["id"] for b in rep["bases"] if b["common"]}
res = {"library_version": version, "commit": COMMIT, "planted_replayed": len(new_rows),
       "replay_seconds": rep.get("seconds"), "fresh_seconds": new_fr.get("seconds")}

# ---- 1 real candidates
def cand_counts(b):
    c = defaultdict(Counter)
    for it in b["items"]:
        c[it["source"]][it["status"]] += 1
        c["all"][it["status"]] += 1
    return {k: dict(v) for k, v in c.items()}


res["real_candidates"] = {"old": cand_counts(old_base), "new": cand_counts(new_base)}
ok = lambda it: (it["case"], it["ref_id"], it["where"], it["quote"])  # noqa: E731
oi = {ok(it): it for it in old_base["items"]}
ni = {ok(it): it for it in new_base["items"]}
res["real_candidates_changed"] = [{"case": k[0], "ref_id": k[1], "where": k[2], "quote": k[3][:200],
                                   "old": oi[k]["status"] if k in oi else None,
                                   "new": ni[k]["status"] if k in ni else None,
                                   "old_note": oi[k]["note"][:200] if k in oi else None,
                                   "new_note": ni[k]["note"][:300] if k in ni else None}
                                  for k in list(oi) + [k for k in ni if k not in oi]
                                  if (oi.get(k) or {}).get("status") != (ni.get(k) or {}).get("status")]
res["real_candidates_still_failed"] = [{"case": it["case"], "ref_id": it["ref_id"], "where": it["where"],
                                        "quote": it["quote"][:200], "note": it["note"][:300]}
                                       for it in new_base["items"] if it["status"] != "verified"]

# ---- 2 base counts
res["bases"] = {"old_used": len(old_fr["bases"]), "old_exclusions": old_fr["base_exclusions"],
                "fresh_used": len(new_fr["bases"]), "fresh_exclusions": new_fr["base_exclusions"],
                "replay_common": len(common_ids),
                "replay_not_common": [{k: b[k] for k in ("id", "source", "ref_id", "where", "quote", "status_now",
                                                         "allowances_now", "note_now")}
                                      for b in rep["bases"] if not b["common"]]}
of_set = [(b["case"], b["ref_id"], b["where"], b["quote"]) for b in old_fr["bases"]]
nf_set = [(b["case"], b["ref_id"], b["where"], b["quote"]) for b in new_fr["bases"]]
res["fresh_vs_old_bases"] = {"same_list": of_set == nf_set, "only_old": [x for x in of_set if x not in nf_set],
                             "only_new": [x for x in nf_set if x not in of_set]}
pk = lambda r: (r["case"], r["base_where"], r["base_quote"], r["fault"], r["ref_id"], r["where"], r["quote"])  # noqa
op, np_ = [pk(r) for r in old_rows], [pk(r) for r in new_fr["planted"]]
res["fresh_vs_old_planted"] = {"old_n": len(op), "fresh_n": len(np_), "same_list": op == np_,
                               "only_old": len(set(op) - set(np_)), "only_new": len(set(np_) - set(op))}


# ---- 3 class tables
def class_table(orows, nrows):
    t = {}
    for f in FAULTS + PASSES:
        t[f] = {"expect": "fault" if f in FAULTS else "pass"}
        for e in ENTRIES:
            t[f][e] = {"old": kn(orows, f, e), "new": kn(nrows, f, e)}
        t[f]["E1_fallback"] = {"old": fb(orows, f), "new": fb(nrows, f)}
    return t


res["replay_full"] = class_table(old_rows, new_rows)
res["replay_common"] = class_table([r for r in old_rows if r["base"] in common_ids],
                                   [r for r in new_rows if r["base"] in common_ids])
res["fresh_full"] = class_table(old_rows, new_fr["planted"])


# ---- 4 holes
def status_fault(o, n):
    if n["k"] == n["n"]:
        return "closed"
    if n["k"] > o["k"]:
        return "partly closed"
    return "still open" if n["k"] == o["k"] else "worse"


def status_refuse(o, n):
    if n["k"] == 0:
        return "closed"
    if n["k"] < o["k"]:
        return "partly closed"
    return "still open" if n["k"] == o["k"] else "worse"


holes = []
for f, what in (("b_next", "adjacent wrong pinpoint (next)"), ("b_prev", "adjacent wrong pinpoint (previous)"),
                ("e2", "numeral cut short (substring)"), ("k7", "quote starting mid-word (substring)"),
                ("k8", "negative prefix dropped (substring)"), ("f5", "ellipsis that drops 'not'"),
                ("h2", "wrong place in an unkeyable form")):
    o, n = res["replay_full"][f]["E1"]["old"], res["replay_full"][f]["E1"]["new"]
    holes.append({"hole": what, "class": f, "kind": "let through", "old_caught": s(o), "new_caught": s(n),
                  "status": status_fault(o, n)})
for f, what in (("i5", "ligature"), ("i6", "soft hyphen"), ("i7", "line-break hyphen")):
    o, n = res["replay_full"][f]["E1"]["old"], res["replay_full"][f]["E1"]["new"]
    holes.append({"hole": what, "class": f, "kind": "wrongly refused", "old_refused": s(o), "new_refused": s(n),
                  "status": status_refuse(o, n)})
o, n = res["replay_full"]["h1"]["E1_fallback"]["old"], res["replay_full"]["h1"]["E1_fallback"]["new"]
nh1 = res["replay_full"]["h1"]["E1"]["new"]["n"]
holes.append({"hole": "right place in an unkeyable form passes only by whole-document fallback", "class": "h1",
              "kind": "fallback (refused at file level)", "old_fallback": f"{o}/{nh1}", "new_fallback": f"{n}/{nh1}",
              "status": "closed" if n == 0 else ("partly closed" if n < o else "still open")})
oc, nc = res["real_candidates"]["old"]["all"], res["real_candidates"]["new"]["all"]
holes.append({"hole": "unchanged real citations not verified at the pinpoint", "class": "real", "kind": "real",
              "old": f"verified {oc.get('verified', 0)}, found {oc.get('found', 0)}, failed {oc.get('failed', 0)}",
              "new": f"verified {nc.get('verified', 0)}, found {nc.get('found', 0)}, failed {nc.get('failed', 0)}",
              "status": "partly closed" if nc.get("verified", 0) > oc.get("verified", 0) else "still open"})
res["holes"] = holes

# ---- 5 regressions (class level, every entry; item level at E1)
reg = []
for scope in ("replay_full", "replay_common", "fresh_full"):
    for f, d in res[scope].items():
        for e in ENTRIES:
            o, n = d[e]["old"], d[e]["new"]
            if not o["n"] or not n["n"]:
                continue
            ro, rn = o["k"] / o["n"], n["k"] / n["n"]
            if (d["expect"] == "fault" and rn < ro) or (d["expect"] == "pass" and rn > ro):
                reg.append({"scope": scope, "class": f, "entry": e, "expect": d["expect"], "old": s(o), "new": s(n)})
res["class_regressions"] = reg
item_reg = defaultdict(list)
for a, b in zip(old_rows, new_rows):
    for e in ENTRIES:
        ha, hb = hit(a, e), hit(b, e)
        if ha is None or hb is None:
            continue
        worse = (a["expect"] == "fault" and ha and not hb) or (a["expect"] == "pass" and hb and not ha)
        if worse:
            item_reg[f"{e}|{a['fault']}"].append({"base": b["base"], "ref_id": b["ref_id"], "where": b["where"],
                                                  "quote": b["quote"][:240], "detail": b["detail"],
                                                  "old": outcome(a, e), "new": outcome(b, e),
                                                  "old_said": (said(a, e) or "")[:240],
                                                  "new_said": (said(b, e) or "")[:240]})
res["item_regressions"] = dict(item_reg)
res["item_regression_counts"] = {k: len(v) for k, v in item_reg.items()}

# ---- 6 residual misses / refusals at E1 (replay), with examples
resid = {}
for f in FAULTS + PASSES:
    bad = [r for r in new_rows if r["fault"] == f and r.get("E1") and
           ((r["expect"] == "fault" and outcome(r, "E1") != "error") or
            (r["expect"] == "pass" and outcome(r, "E1") in ("error", "warning", "pass-fallback")))]
    if bad:
        resid[f] = {"n": len(bad), "outcomes": dict(Counter(outcome(r, "E1") for r in bad)),
                    "items": [{"base": r["base"], "ref_id": r["ref_id"], "where": r["where"], "quote": r["quote"],
                               "base_where": r["base_where"], "base_quote": r["base_quote"], "detail": r["detail"],
                               "E1": outcome(r, "E1"), "said": said(r, "E1"), "allowances": r.get("allowances_now"),
                               "code": r.get("code_now")} for r in bad]}
res["e1_residuals"] = resid

# ---- 7 h forms, E1 outcomes old vs new
hf = defaultdict(lambda: {"old": Counter(), "new": Counter()})
for a, b in zip(old_rows, new_rows):
    if a["fault"] in ("h1", "h2"):
        k = f"{a['fault']}|{a['detail'].split(':')[0]}"
        hf[k]["old"][outcome(a, "E1")] += 1
        hf[k]["new"][outcome(b, "E1")] += 1
res["h_forms_E1"] = {k: {"old": dict(v["old"]), "new": dict(v["new"])} for k, v in sorted(hf.items())}

# ---- 8 modal-elision probe
mp = rep["modal_probe"]
res["modal_probe"] = {"n": len(mp), "E1": dict(Counter(x["E1"]["outcome"].split(" [")[0] for x in mp)),
                      "status": dict(Counter(x["status_now"] for x in mp)),
                      "exact": dict(Counter(str(x["exact_now"]) for x in mp)),
                      "elision_allowance": sum(1 for x in mp if any(a.startswith("an elision")
                                                                    for a in x["allowances_now"])),
                      "E4_file": dict(Counter((x["E4"]["file"]["outcome"]).split(" [")[0] for x in mp)),
                      "E4_draft": dict(Counter((x["E4"]["draft"]["outcome"]).split(" [")[0] for x in mp)),
                      "by_word": dict(Counter(x["detail"].split("'")[1].lower() for x in mp)),
                      "items": mp}
res["e4_codes_new_by_fault_file"] = {}
cc = defaultdict(Counter)
for r in new_rows:
    for c, sev in (r.get("E4") or {}).get("file", {}).get("codes", []) or []:
        cc[r["fault"]][f"{c}/{sev}"] += 1
res["e4_codes_new_by_fault_file"] = {k: dict(v) for k, v in cc.items()}
(OUT / "RESULTS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")

# ---- TABLES.md
L = ["# TABLES: planted faults, first run vs commit 59e5288 (script-made by compare.py)", "",
     f"Library version {version}, commit {COMMIT}. First run: ..\\mech_faults (version 0.3.0, copy of 15:29). "
     f"Fault rows: caught = the library's own error. Should-pass rows: refused = error (plus warning at E4 draft). "
     f"REPLAY = the first run's {len(new_rows)} planted items byte for byte on the new library. "
     f"Reference passage text identical in both snapshots (checked before running).", ""]
L += ["## 1. Unmodified real candidates (base.json old vs new; RESULTS.json real_candidates)", "",
      "| source | old verified | old found | old failed | new verified | new found | new failed |",
      "|---|---|---|---|---|---|---|"]
for src in ("programs", "adapt", "all"):
    o, n = res["real_candidates"]["old"].get(src, {}), res["real_candidates"]["new"].get(src, {})
    L.append(f"| {src} | {o.get('verified', 0)} | {o.get('found', 0)} | {o.get('failed', 0)} | {n.get('verified', 0)} "
             f"| {n.get('found', 0)} | {n.get('failed', 0)} |")
L += ["", "Status changed (old -> new):", ""]
for x in res["real_candidates_changed"]:
    L.append(f"- {x['case']} {x['ref_id']} {x['where']}: {x['old']} -> {x['new']}: “{x['quote'][:90]}” | new note: "
             f"{(x['new_note'] or '')[:160]}")
L += ["", "## 2. Base items", "",
      f"- First run: {res['bases']['old_used']} bases. Fresh run at the new commit: {res['bases']['fresh_used']} "
      f"bases; same list as the first run: {res['fresh_vs_old_bases']['same_list']} "
      f"(only old {len(res['fresh_vs_old_bases']['only_old'])}, only new {len(res['fresh_vs_old_bases']['only_new'])}).",
      f"- Fresh planted set: {res['fresh_vs_old_planted']['fresh_n']} items vs {res['fresh_vs_old_planted']['old_n']}; "
      f"same list: {res['fresh_vs_old_planted']['same_list']} (only old {res['fresh_vs_old_planted']['only_old']}, "
      f"only new {res['fresh_vs_old_planted']['only_new']}).",
      f"- Replay common base (old bases still verified at the pinpoint, no allowance but a trailing mark): "
      f"{res['bases']['replay_common']} of {len(rep['bases'])}."]
for b in res["bases"]["replay_not_common"]:
    L.append(f"  - not common: {b['id']} {b['ref_id']} {b['where']} status {b['status_now']} "
             f"{b['allowances_now']}: {b['note_now'][:160]}")
L += [f"- Fresh exclusions: {json.dumps(res['bases']['fresh_exclusions'])}",
      f"- Old exclusions: {json.dumps(res['bases']['old_exclusions'])}"]


def ctab(name, t):
    out = ["", f"## {name}", "",
           "| class | expect | E1 old | E1 new | E2 old | E2 new | E3 old | E3 new | E4 draft old | E4 draft new | "
           "E4 file old | E4 file new | E1 fallback old | E1 fallback new |", "|---|" * 1 + "---|" * 13]
    for f, d in t.items():
        out.append(f"| {f} | {d['expect']} | " + " | ".join(f"{s(d[e]['old'])} | {s(d[e]['new'])}" for e in ENTRIES)
                   + f" | {d['E1_fallback']['old']} | {d['E1_fallback']['new']} |")
    return out


L += ctab("3a. REPLAY, full old base (202 bases; fault rows = caught k/n, pass rows = refused k/n)",
          res["replay_full"])
L += ctab(f"3b. REPLAY, common base ({len(common_ids)} bases)", res["replay_common"])
L += ctab(f"3c. FRESH run at the new commit ({res['bases']['fresh_used']} bases) vs first run", res["fresh_full"])
L += ["", "## 4. Holes of the first report, by the numbers at E1 (REPLAY, full base)", "",
      "| hole | class | old | new | status |", "|---|---|---|---|---|"]
for h in holes:
    o = h.get("old_caught") or h.get("old_refused") or h.get("old_fallback") or h.get("old")
    n = h.get("new_caught") or h.get("new_refused") or h.get("new_fallback") or h.get("new")
    lab = {"let through": "caught", "wrongly refused": "refused"}.get(h["kind"], h["kind"])
    L.append(f"| {h['hole']} | {h['class']} | {lab} {o} | {lab} {n} | {h['status']} |")
L += ["", "## 5. Regressions", "", "Class level (any entry, any scope; fault rate down or refusal rate up):", ""]
L += [f"- {r['scope']} {r['class']} {r['entry']} ({r['expect']}): {r['old']} -> {r['new']}" for r in reg] or ["- none"]
L += ["", "Item level (same planted item, REPLAY: caught before and not now, or refused now and not before):", ""]
L += [f"- {k}: {v}" for k, v in sorted(res["item_regression_counts"].items())] or ["- none"]
for k, v in sorted(item_reg.items()):
    for x in v[:2]:
        L.append(f"  - {k}: {x['ref_id']} {x['where']} “{x['quote'][:110]}” ({x['detail'][:60]}): {x['old']} -> "
                 f"{x['new']}; now: {x['new_said'][:180]}")
L += ["", "## 6. Residual E1 misses / refusals / fallbacks (REPLAY), two examples each (all in RESULTS.json "
          "e1_residuals)", ""]
for f, d in resid.items():
    L.append(f"- {f}: {d['n']} {d['outcomes']}")
    for x in d["items"][:2]:
        L.append(f"  - {x['ref_id']} at “{x['where']}” (base {x['base_where']}): “{x['quote'][:120]}” ({x['detail'][:70]})"
                 f" -> {x['E1']}: {(x['said'] or '')[:200]}")
L += ["", "## 7. Unkeyable pinpoint forms, E1 outcomes old -> new (REPLAY)", "", "| class | form | old | new |",
      "|---|---|---|---|"]
for k, v in res["h_forms_E1"].items():
    f, form = k.split("|")
    L.append(f"| {f} | {form} | {v['old']} | {v['new']} |")
m_ = res["modal_probe"]
L += ["", "## 8. Probe (not in the old/new comparison): elision dropping a modal, same bases, seed 20261208", "",
      f"- n = {m_['n']} (words: {m_['by_word']}); E1 {m_['E1']}; status {m_['status']}; with an elision allowance "
      f"{m_['elision_allowance']}; exact {m_['exact']}; E4 draft {m_['E4_draft']}; E4 file {m_['E4_file']}."]
for x in mp[:2]:
    L.append(f"  - {x['ref_id']} {x['where']}: “{x['quote'][:120]}” ({x['detail']}) -> {x['E1']['outcome']}")
L += ["", "## 9. E4 file-level citation codes at the new commit, by class (REPLAY)", ""]
L += [f"- {k}: {v}" for k, v in res["e4_codes_new_by_fault_file"].items()]
bo, bn = J(OUT / "bracket_probe_old.json"), J(OUT / "bracket_probe_new.json")
assert [x["quote"] for x in bo] == [x["quote"] for x in bn]
res["bracket_probe"] = {"n": len(bn), "old": dict(Counter(x["status"] for x in bo)),
                        "new": dict(Counter(x["status"] for x in bn)),
                        "items": [{**n, "old_status": o["status"]} for o, n in zip(bo, bn)]}
L += ["", "## 10. Probe added after the run (regression hunt): verbatim quotation containing a bracketed label of the "
          "source (\"[P0090]\"), bracket_probe.py on both snapshots", "",
      f"- n = {len(bn)}; old {res['bracket_probe']['old']}; new {res['bracket_probe']['new']}."]
for o, n in list(zip(bo, bn))[:2]:
    L.append(f"  - {n['ref_id']} {n['where']}: “{n['quote']}” -> old {o['status']}, new {n['status']}: {n['note'][:150]}")
(OUT / "RESULTS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
(OUT / "TABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("ok;", len(reg), "class regressions;", sum(res["item_regression_counts"].values()), "item regressions")
