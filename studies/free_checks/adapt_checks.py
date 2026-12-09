"""Free checks (no model call) on the ADAPT lane's saved outputs.

Reads examples\\hinge\\live\\**, lanes\\ADAPT\\** under C:\\dev\\patents. Library code from src_snapshot.
No adapter is invoked: only judge.Question.key(), exegize.sentences(), check_citations(reader=None)
(the regex path) and model.Pincite (pure code) are called. Writes results_adapt.json.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT / "snap" / "src"))
ROOT = OUT / "snap"  # copy of C:\dev\patents, see snap/TAKEN_AT.txt
LIVE = ROOT / "examples" / "hinge" / "live"
ADAPT = ROOT / "lanes" / "ADAPT"

from patents import judge as J  # noqa: E402
from patents import lenient  # noqa: E402
from patents.exegize import _QUOTE, _resolve, check_citations, sentences  # noqa: E402
from patents.model import Matter, Pincite, normalize  # noqa: E402

assert J.config.judge is None


def jl(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


res: dict = {}

# ------------------------------------------------------------------ 1. calls
calls = {}
for name, p in [("live (top: calls.json, 15 calls)", LIVE / "calls.json"),
                ("run1-judge0.2", LIVE / "run1-judge0.2" / "calls.json"),
                ("run2-judge0.3", LIVE / "run2-judge0.3" / "calls.json"),
                ("run3 (lanes/ADAPT/calls.run3.json)", ADAPT / "calls.run3.json")]:
    d = jl(p)
    cs = d["calls"]
    calls[name] = {
        "summary_as_saved": d["summary"],
        "n_calls": len(cs),
        "by_role_and_kind": dict(Counter(c["role"] for c in cs)),
        "by_model": dict(Counter(c.get("reported", c["model"]) for c in cs)),
        "errors": sum(1 for c in cs if "error" in c), "timed_out": sum(1 for c in cs if c.get("timed_out")),
        "rc_nonzero": sum(1 for c in cs if c.get("rc") not in (0, None)),
        "requested_vs_reported_model_differ": sum(1 for c in cs if c.get("reported") and c["reported"] != c["model"]),
        "secs_total": round(sum(c.get("secs", 0) for c in cs), 1),
        "notional_cost_usd": round(sum(c.get("cost_usd_notional") or 0 for c in cs), 4),
    }
res["calls"] = calls

# ------------------------------------------------------------------ 2. verdict caches
JUROR = re.compile(r"\[(claude-[a-z0-9-]+) (adapt-judge/[0-9.]+)( \(retried\))?\] (pass|fail):")
caches = {}
for p in sorted(LIVE.rglob("verdicts*.json")):
    d = jl(p)
    rows = list(d.values())
    jur = Counter()
    for v in rows:
        for mm in JUROR.finditer(v.get("reason", "")):
            jur[(v["question"]["kind"], mm[1], mm[2], mm[4])] += 1
    caches[str(p.relative_to(LIVE))] = {
        "n_verdicts": len(rows),
        "by_kind": dict(Counter(v["question"]["kind"] for v in rows)),
        "ok_by_kind": {k: f"{sum(1 for v in rows if v['question']['kind'] == k and v['ok'])}/"
                          f"{sum(1 for v in rows if v['question']['kind'] == k)}"
                       for k in sorted({v["question"]["kind"] for v in rows})},
        "split": sum(1 for v in rows if v.get("reason", "").startswith("SPLIT")),
        "split_items": [f"{v['question']['kind']}: {v['question']['statement'][:90]} -> {v['reason'][:60]}"
                        for v in rows if v.get("reason", "").startswith("SPLIT")],
        "retried_in_by_or_reason": sum(1 for v in rows if "(retried)" in v.get("by", "") + v.get("reason", "")),
        "jurors": {" ".join(k): n for k, n in sorted(jur.items())},
        "by_values": dict(Counter(v.get("by") for v in rows)),
        "labelled_by_person": sum(1 for v in rows if v.get("label")),
        "shown_starts_with_source_label": sum(1 for v in rows if v["question"]["shown"].lstrip().startswith("[")),
        "question_label_field": dict(Counter(v["question"].get("label", "")[:30] for v in rows)),
    }
res["verdict_caches"] = caches

# ------------------------------------------------------------------ 3. cache key: what salts it?
names = {"no name": "",
         "panel 0.2": "panel(all): claude-sonnet-5-5 + claude-opus-5-5 adapt-judge/0.2",
         "panel 0.3": "panel(all): claude-sonnet-5-5 + claude-opus-5-5 adapt-judge/0.3"}
keytest = {}
for p in sorted(LIVE.rglob("verdicts*.json")):
    d = jl(p)
    hits = Counter()
    for k, v in d.items():
        q = v["question"]
        qq = J.Question(q["kind"], q["statement"], q["shown"], tuple(q.get("rubric") or ()), q.get("label", ""))
        matched = []
        for nm, s in names.items():
            J.config.name = s
            if qq.key() == k:
                matched.append(nm)
        hits[" / ".join(matched) or "none of these"] += 1
    J.config.name = ""
    keytest[str(p.relative_to(LIVE))] = dict(hits)
k02 = set(jl(LIVE / "run1-judge0.2" / "verdicts.adapt-judge-0.2.json"))
k03 = set(jl(LIVE / "run2-judge0.3" / "verdicts.adapt-judge-0.3.json"))
res["cache_key"] = {"stored_keys_reproduced_with_config_name": keytest,
                    "keys_shared_by_0.2_and_0.3_caches": len(k02 & k03), "n_0.2": len(k02), "n_0.3": len(k03),
                    "same_key_different_verdict_ok": sum(
                        1 for k in k02 & k03 if jl(LIVE / "run1-judge0.2" / "verdicts.adapt-judge-0.2.json")[k]["ok"]
                        != jl(LIVE / "run2-judge0.3" / "verdicts.adapt-judge-0.3.json")[k]["ok"])}

# ------------------------------------------------------------------ 4. reader stability (3 saved runs, same draft)
runs = {"run1": LIVE / "run1-judge0.2" / "draft.reading.json", "run2": LIVE / "run2-judge0.3" / "draft.reading.json",
        "run3": LIVE / "draft.reading.json"}
hand = jl(ROOT / "examples" / "hinge" / "draft.items.json")
items = {k: jl(p)["items"] for k, p in runs.items()}
items["hand"] = hand


def sig_full(it):
    keep = ("kind", "ref", "where", "quote", "rejection", "argument", "element")
    return tuple((f, normalize(str(it.get(f)))) for f in keep if it.get(f) not in (None, "", []))


def sig_src(it):
    return (it.get("kind"), normalize(it.get("source", "")))


stab = {"n_items": {k: len(v) for k, v in items.items()},
        "kinds": {k: dict(Counter(i.get("kind") for i in v)) for k, v in items.items()}, "pairs": {}}
for a, b in combinations(items, 2):
    out = {}
    for nm, f in (("kind+source", sig_src), ("structured fields (kind, ref, where, quote, rejection, argument, element)", sig_full)):
        A, Bs = Counter(map(f, items[a])), Counter(map(f, items[b]))
        inter = sum((A & Bs).values())
        out[nm] = {"common": inter, "only_" + a: sum((A - Bs).values()), "only_" + b: sum((Bs - A).values()),
                   "jaccard": round(inter / max(1, sum((A | Bs).values())), 3)}
    stab["pairs"][f"{a} vs {b}"] = out
# fact ids used by each attack, as (rejection, argument, sorted fact kinds)
def attack_facts(its):
    byid = {i.get("id"): i for i in its if i.get("id")}
    return sorted((i.get("rejection"), i.get("argument"), tuple(sorted(byid.get(f, {}).get("kind", "?") for f in i.get("facts", []))))
                  for i in its if i.get("kind") == "attack")
stab["attacks_with_fact_kinds"] = {k: attack_facts(v) for k, v in items.items()}
stab["sources_not_in_draft"] = {}
draft = (ROOT / "examples" / "hinge" / "draft.txt").read_text(encoding="utf-8")
for k, v in items.items():
    stab["sources_not_in_draft"][k] = sum(1 for i in v if normalize(i.get("source", "")) not in normalize(draft))
stab["where_forms"] = {k: dict(Counter(("record form" if re.fullmatch(r"\d+:\d+-\d+|\[\d{3,5}\]", str(i.get("where")))
                                        else "draft form") for i in v if i.get("where"))) for k, v in items.items()}
stab["attempts"] = {k: jl(p).get("attempts") for k, p in runs.items()}
stab["planted_faults"] = {k: {"fault1_quote_not_found_error": jl(p).get("planted_fault_1_quote_not_found_error"),
                              "fault2_torsion_spring": jl(p).get("planted_fault_2_torsion_spring")}
                          for k, p in runs.items()}
stab["hold_to_draft_issues"] = {k: jl(p).get("hold_to_draft_issues") for k, p in runs.items()}
res["reader_stability"] = stab

# ------------------------------------------------------------------ 5. writer log
w = jl(LIVE / "writer.log.json")
res["writer"] = {"paragraphs": w["paragraphs"], "refused_by_guard_saved": w["refused_by_guard"],
                 "attempts": dict(Counter(x.get("attempts") for x in w["log"])),
                 "unchanged_paragraphs": sum(1 for x in w["log"] if normalize(x["in"]) == normalize(x["out"])),
                 "char_ratio_out_over_in": [round(len(x["out"]) / max(1, len(x["in"])), 2) for x in w["log"]]}
rt = jl(LIVE / "roundtrip.json")
rt3 = jl(ADAPT / "roundtrip.run3.json")
res["round_trip"] = {"live/roundtrip.json": {"same": rt["same"], "differences": len(rt["differences"]),
                                             "wording": len(rt["wording"]), "refused": rt["refused_paragraphs"]},
                     "lanes/ADAPT/roundtrip.run3.json": {k: (len(v) if isinstance(v, list) else v)
                                                         for k, v in rt3.items() if k in ("same", "differences", "wording", "refused_paragraphs")}}

# ------------------------------------------------------------------ 6. citation reader outputs
cit = {}
all_chunks = {}
for case in ("19082775", "19658292", "18411942"):
    m = Matter.from_json(ROOT / "examples" / f"real_{case}" / "matter.json")
    one = {}
    for tag in ("", ".recheck"):
        d = jl(ADAPT / "citations" / f"{case}{tag}.json")
        rows = d["rows"]
        fails = [r for r in rows if r["result"] == "failed"]
        one["saved" + tag] = {
            "rows": len(rows), "results": dict(Counter(r["result"] for r in rows)),
            "failed": len(fails),
            "failed_by_note": dict(Counter(("in ref, not at pinpoint" if "but not at" in (r.get("note") or "")
                                            else "not in ref") + f" | {r.get('reference')}" for r in fails)),
            "failed_tolerant_true": sum(1 for r in fails if r.get("tolerant") is True),
            "summary_saved": {k: d["summary"][k] for k in ("model_calls", "citations_found", "quoted")},
        }
    rows = jl(ADAPT / "citations" / f"{case}.json")["rows"]
    # my own recheck with the snapshot code (no model): Pincite on each saved quoted reading
    now = Counter()
    changed = []
    for r in rows:
        if r["result"] in ("verified", "found", "failed", "unchecked") and r.get("quote") and r.get("where"):
            ref = _resolve(m, r["reference"])
            with lenient():
                pc = Pincite(ref, r["where"], r["quote"])
            now[pc.status] += 1
            if pc.status != r["result"]:
                changed.append(f"{r['reference']} {r['where']}: {r['result']} -> {pc.status}")
    one["recheck_with_snapshot_code"] = {"results": dict(now), "changed_vs_saved_first_run": changed[:20],
                                         "n_changed": len(changed)}
    # where-forms: does the pinpoint key into the passage index?
    wf = Counter()
    for r in rows:
        if r.get("where") and r["result"] not in ("not-read", "bad-item", "not-in-draft", "reference-not-of-record"):
            ref = _resolve(m, r.get("reference") or "")
            if ref is None:
                continue
            w_ = str(r["where"])
            rng = bool(re.search(r"\d\s*[-–]\s*\[?\d", w_)) or "ll." in w_ or "pp." in w_
            wf[("range" if rng else "single") + " | " + ("keyed" if ref.passage(w_) is not None else "NOT keyed")] += 1
    one["pinpoints_keyed"] = dict(wf)
    # quotations that hold several quoted pieces (a merge of separate quotations)
    one["quote_with_inner_quote_marks"] = sum(1 for r in rows if r.get("quote") and re.search(r'["\u201c\u201d]', r["quote"]))
    one["failed_with_inner_quote_marks"] = sum(1 for r in rows if r["result"] == "failed" and r.get("quote")
                                               and re.search(r'["\u201c\u201d]', r["quote"]))
    # one quotation attached to several pinpoints of one citation (same chunk, same quote, different where)
    qmap = defaultdict(set)
    for r in rows:
        if r.get("quote"):
            qmap[(r["chunk"], normalize(r["quote"]))].add(r.get("where"))
    one["same_quote_several_pinpoints"] = sum(1 for v in qmap.values() if len(v) > 1)
    # regex path (no reader) on the same paragraphs
    chunks = {}
    for r in rows:
        if r.get("paragraph"):
            chunks[r["chunk"]] = r["paragraph"]
    all_chunks[case] = (m, chunks, rows)
    rx = []
    for i, ch in chunks.items():
        rx += check_citations(ch, m)
    one["regex_path_on_saved_chunks"] = {"chunks_available": len(chunks),
                                         "chunks_total_in_run": d["summary"]["model_calls"] if False else None,
                                         "citations_found": len(rx), "results": dict(Counter(r["result"] for r in rx))}
    cit[case] = one
fm = (ADAPT / "failures.md").read_text(encoding="utf-8")
cls = Counter(re.findall(r"^\| \d+ \| \d+ \|[^|]*\|[^|]*\| ([A-F]) \|", fm, re.M))
cit["failures_md"] = {"rows": len(re.findall(r"^\| \d+ \| \d{8} \|", fm, re.M)), "by_class_letter": dict(cls),
                      "legend_for_classes_present_in_file": False}
cit["totals"] = {
    "citations_found_first_run": sum(jl(ADAPT / "citations" / f"{c}.json")["summary"]["citations_found"] for c in ("19082775", "19658292", "18411942")),
    "failed_first_run": sum(cit[c]["saved"]["failed"] for c in ("19082775", "19658292", "18411942")),
    "failed_recheck": sum(cit[c]["saved.recheck"]["failed"] for c in ("19082775", "19658292", "18411942")),
    "failed_snapshot_recheck": sum(cit[c]["recheck_with_snapshot_code"]["results"].get("failed", 0) for c in ("19082775", "19658292", "18411942")),
    "regex_path_citations_on_saved_chunks": sum(cit[c]["regex_path_on_saved_chunks"]["citations_found"] for c in ("19082775", "19658292", "18411942")),
}
res["citations"] = cit

# ------------------------------------------------------------------ 7. sentence splitter
def split_checks(text, cites=()):
    ss = sentences(text)
    joined = [normalize(s) for s in ss]
    flat = normalize(text)
    quotes = [normalize(q[1]) for q in _QUOTE.finditer(re.sub(r"\s+", " ", text))]
    q_split = [q for q in quotes if q in flat and not any(q in s for s in joined)]
    c_split = [c for c in {normalize(c) for c in cites if c} if c in flat and not any(c in s for s in joined)]
    tiny = [s for s in ss if len(s) < 15]
    return {"sentences": len(ss), "chars": len(text), "quotes": len(quotes), "quote_split_across_sentences": len(q_split),
            "quote_split_examples": q_split[:4], "cites_checked": len({c for c in cites if c}),
            "cite_split_across_sentences": len(c_split), "cite_split_examples": c_split[:6],
            "sentences_under_15_chars": len(tiny), "tiny_examples": tiny[:6]}


sp = {}
for nm, p in [("hinge/draft.txt", ROOT / "examples" / "hinge" / "draft.txt"),
              ("live/argue.template.txt", LIVE / "argue.template.txt"),
              ("live/argue.written.txt", LIVE / "argue.written.txt")]:
    sp[nm] = split_checks(p.read_text(encoding="utf-8"))
sp["live/roundtrip.json text"] = split_checks(rt["text"])
for case, (m, chunks, rows) in all_chunks.items():
    agg = Counter()
    ex_c, ex_q = [], []
    for i, ch in chunks.items():
        r = split_checks(ch, [x.get("cite") for x in rows if x.get("chunk") == i])
        for k in ("sentences", "quotes", "quote_split_across_sentences", "cites_checked", "cite_split_across_sentences",
                  "sentences_under_15_chars"):
            agg[k] += r[k]
        ex_c += r["cite_split_examples"]
        ex_q += r["quote_split_examples"]
    sp[f"real_{case} draft chunks (saved paragraphs only)"] = dict(agg) | {"chunks": len(chunks),
                                                                         "cite_split_examples": ex_c[:8],
                                                                         "quote_split_examples": ex_q[:4]}
res["sentences"] = sp

# exegize._QUOTE pairing: matches that are plainly the stretch BETWEEN two quotations (start with closing
# punctuation, or hold a markdown heading), which then feed the quote-not-carried check
mis = {}
for case, (m, chunks, rows) in all_chunks.items():
    allq = [q[1] for ch in chunks.values() for q in _QUOTE.finditer(re.sub(r"\s+", " ", ch))]
    bad = [q for q in allq if re.match(r"\s*[).,;]", q) or "###" in q]
    mis[f"real_{case}"] = {"quote_matches": len(allq), "plainly_mispaired": len(bad), "examples": [b[:80] for b in bad[:4]]}
res["quote_pairing"] = mis

# look-up passes (rows 14-16): two saved logs
lk = {}
for nm in ("lookup_live.log", "lookup_live.second.log"):
    t = (ADAPT / nm).read_text(encoding="utf-8", errors="replace")
    # the log lines are cut at a fixed width, so read the leading fields only
    rr = []
    for x in t.splitlines():
        mm = re.match(r'\{"model": "([^"]+)", "case": "([^"]+)", "mode": "([^"]+)", .*?"ok": (true|false)', x)
        if mm:
            used = re.search(r"\((\d+) look", x)
            rr.append((mm[1], mm[2], mm[3], mm[4], used[1] if used else "0 seen in the (cut) line"))
    summ = [x for x in t.splitlines() if x.startswith("{'total'")]
    lk[nm] = {"results": len(rr),
              "by_case_mode_ok": dict(Counter(f"{c} | {mo} | {md} | ok={ok} | lookups={u}" for md, c, mo, ok, u in rr)),
              "summary_line": summ[-1] if summ else None}
lk["totals"] = {"result_rows": sum(v["results"] for v in lk.values() if isinstance(v, dict) and "results" in v)}
res["lookups"] = lk

# 0.2 vs 0.3: per statement, supports verdicts
v02 = jl(LIVE / "run1-judge0.2" / "verdicts.adapt-judge-0.2.json")
v03 = jl(LIVE / "run2-judge0.3" / "verdicts.adapt-judge-0.3.json")
res["judge_0.2_vs_0.3_same_question"] = [
    {"kind": v02[k]["question"]["kind"], "statement": v02[k]["question"]["statement"][:90],
     "0.2": v02[k]["reason"][:40], "0.3": v03[k]["reason"][:40]}
    for k in sorted(set(v02) & set(v03)) if v02[k]["ok"] != v03[k]["ok"]]

# ------------------------------------------------------------------ 8. logs: ModelOutputError / retried
logs = {}
for p in list(ADAPT.glob("*.log")) + list(LIVE.rglob("*.log")):
    t = p.read_text(encoding="utf-8", errors="replace")
    logs[str(p.relative_to(ROOT))] = {"ModelOutputError": t.count("ModelOutputError"), "retried": t.count("(retried)"),
                                      "ModelError": t.count("ModelError"), "ModelLimited": t.count("ModelLimited"),
                                      "could not be judged": t.count("could not be judged")}
res["logs"] = logs

(OUT / "results_adapt.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
print("ok")
