r"""All analysis of the recheck re-read, from the two frozen ITEMS.json files, this folder's verdicts\, raw\ and calls\,
and the switch-off Sonnet verdicts already on file (judge_expand and judge_expand2, claude-sonnet-5-5 main; read-only).
Writes RESULTS.json, TABLES.md and FLIPS.md.

    python -B scripts/analyze.py

Scoring on parsed fields only (no reading of any model's prose by code): switch off = the cached verdict's `ok`;
switch on = the recheck record's `final_ok` (the first Sonnet read, or the Opus escalation read when the Sonnet read's
label and ok disagreed); `judged` false = not judged (the Opus read's own label and ok disagreed). Miss = bad item
passed; false refusal = sound item refused. Not-judged items are never counted as pass or refuse silently: rates are
given with them excluded and with them counted as refused (a refused bad item is caught; a refused sound item is a
false refusal). Harm (pre-set) = more bad items passed, or more sound items refused, under the switch than without it.
"""
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETS = {"first": ROOT.parent / "judge_expand", "second": ROOT.parent / "judge_expand2"}
WANT = {"first": "0f350ba003b3be79caa9b630fa6970aacfdef901ea3624470370dd44448fa4a1",
        "second": "f1d021fc2192f8f100cb8feec44ccd6398647269406dec99a18a7827fc0acbcf"}
PARTS = ("first.supports", "first.absent", "second.supports")
KINDS = ("supports", "absent")
TYPES = {"supports": ("t2", "t3", "t4", "t5", "t6", "t7"), "absent": ("a1", "a2", "a3")}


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


def mcnemar(b, c):
    """Exact McNemar (binomial on the discordant pairs, p = 1/2). b = off-pass -> on-refuse, c = off-refuse -> on-pass.
    two_sided; harm_one_sided = P(X >= harmful count) where the harmful direction is given by the caller."""
    n = b + c
    if n == 0:
        return {"discordant": 0, "two_sided": 1.0}
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return {"discordant": n, "two_sided": round(min(1.0, 2 * tail), 6)}


def upper_tail(x, n):
    return round(sum(math.comb(n, i) for i in range(x, n + 1)) / 2 ** n, 6) if n else 1.0


def load_cache(root, tag):
    p, s = root / "verdicts" / f"{tag}.json", root / "calls" / f"{tag}.summary.json"
    if not p.exists() or not s.exists():
        return {}, {}
    cache = json.loads(p.read_text(encoding="utf-8"))
    summ = json.loads(s.read_text(encoding="utf-8"))
    return {i: cache[k] for i, k in summ["keys"].items() if k in cache}, summ


ITEMS, OFF, ON, SUMM = {}, {}, {}, {}
sha = {}
for s, root in SETS.items():
    b = (root / "ITEMS.json").read_bytes()
    sha[s] = hashlib.sha256(b).hexdigest()
    assert sha[s] == WANT[s], (s, sha[s])
    for x in json.loads(b.decode("utf-8"))["items"]:
        ITEMS[f"{s}:{x['id']}"] = dict(x, set=s, uid=f"{s}:{x['id']}")
    off, _ = load_cache(root, "claude-sonnet-5-5.main")
    for i, v in off.items():
        OFF[f"{s}:{i}"] = v
for part in PARTS:
    s = part.split(".")[0]
    on, summ = load_cache(ROOT, f"recheck.{part}")
    SUMM[part] = summ
    for i, v in on.items():
        ON[f"{s}:{i}"] = v


def off_ok(u):
    v = OFF.get(u)
    return None if v is None else bool(v["ok"])


def on_rec(u):
    v = ON.get(u)
    if v is None:
        return None
    rc = v.get("recheck") or {}
    judged = rc.get("judged", True) and not v.get("not_judged")
    return {"judged": bool(judged), "final_ok": rc.get("final_ok") if judged else None, "rc": rc, "v": v}


def on_ok(u, nj_as_refused=False):
    r = on_rec(u)
    if r is None:
        return None
    if not r["judged"]:
        return False if nj_as_refused else None
    return bool(r["final_ok"])


def cell(xs, f):
    xs = [x for x in xs if f(x["uid"]) is not None]
    bad = [x for x in xs if x["truth"] == "bad"]
    good = [x for x in xs if x["truth"] == "good"]
    return {"miss": rate(sum(f(x["uid"]) for x in bad), len(bad)) if bad else None,
            "false_refusal": rate(sum(not f(x["uid"]) for x in good), len(good)) if good else None}


def on_ex(u):
    return on_ok(u)


def on_nj(u):
    return on_ok(u, nj_as_refused=True)


ALL = list(ITEMS.values())
res = {"items_sha256": sha, "n_items": len(ALL), "off_missing": [u for u in ITEMS if off_ok(u) is None],
       "on_missing": [u for u in ITEMS if on_rec(u) is None],
       "not_judged": [u for u in ITEMS if on_rec(u) is not None and not on_rec(u)["judged"]]}

# ---------------------------------------------------------------- paired comparison (judged items; and nj as refused)
res["paired"] = {}
for k in KINDS:
    res["paired"][k] = {}
    for truth in ("bad", "good"):
        for mode, f in (("not_judged_excluded", on_ex), ("not_judged_as_refused", on_nj)):
            xs = [x["uid"] for x in ALL if x["kind"] == k and x["truth"] == truth
                  and off_ok(x["uid"]) is not None and f(x["uid"]) is not None]
            t = Counter((off_ok(u), f(u)) for u in xs)
            pp, pr, rp, rr = t[(True, True)], t[(True, False)], t[(False, True)], t[(False, False)]
            m = mcnemar(pr, rp)
            # harm: bad items -> more passed under the switch (refuse->pass flips, rp); sound items -> more refused (pr)
            harm, help_ = (rp, pr) if truth == "bad" else (pr, rp)
            m["harm_one_sided"] = upper_tail(harm, pr + rp)
            res["paired"][k].setdefault(truth, {})[mode] = {
                "n": len(xs), "off_pass_on_pass": pp, "off_pass_on_refuse": pr, "off_refuse_on_pass": rp,
                "off_refuse_on_refuse": rr, "harmful_flips": harm, "helpful_flips": help_, "mcnemar": m,
                "harm": harm > help_}

# ---------------------------------------------------------------- rates under the switch (and off, same items)
res["rates"] = {}
for k in KINDS:
    xs = [x for x in ALL if x["kind"] == k]
    res["rates"][k] = {"on_excluded": cell(xs, on_ex), "on_nj_refused": cell(xs, on_nj), "off": cell(xs, off_ok),
                       "by_set": {s: {"on_excluded": cell([x for x in xs if x["set"] == s], on_ex),
                                      "on_nj_refused": cell([x for x in xs if x["set"] == s], on_nj),
                                      "off": cell([x for x in xs if x["set"] == s], off_ok)}
                                  for s in SETS if any(x["set"] == s for x in xs)},
                       "by_type": {t: {"on_excluded": cell([x for x in xs if x["fault"] and x["fault"]["type"] == t], on_ex)["miss"],
                                       "off": cell([x for x in xs if x["fault"] and x["fault"]["type"] == t], off_ok)["miss"]}
                                   for t in TYPES[k]}}
sup_good = [x for x in ALL if x["kind"] == "supports" and x["truth"] == "good"]
res["rates"]["supports"]["sound_split"] = {
    h: {"on_excluded": cell([x for x in sup_good if x["hard"] == (h == "hard")], on_ex)["false_refusal"],
        "off": cell([x for x in sup_good if x["hard"] == (h == "hard")], off_ok)["false_refusal"]}
    for h in ("hard", "ordinary")}

# ---------------------------------------------------------------- escalations
esc = []
for u, x in ITEMS.items():
    r = on_rec(u)
    if r and r["rc"].get("escalated"):
        reads = r["rc"].get("reads") or []
        e = r["rc"].get("escalation") or {}
        truth_ok = x["truth"] == "good"
        esc.append({"uid": u, "kind": x["kind"], "truth": x["truth"], "type": (x["fault"] or {}).get("type"),
                    "why": r["rc"].get("why"), "sonnet_label": reads[0]["label"] if reads else None,
                    "sonnet_ok": reads[0]["ok"] if reads else None, "opus_label": e.get("label"), "opus_ok": e.get("ok"),
                    "opus_mismatch": e.get("mismatch"), "judged": r["judged"], "final_ok": r["final_ok"],
                    "opus_right": (r["final_ok"] == truth_ok) if r["judged"] else None, "off_ok": off_ok(u)})
res["escalations"] = esc
res["escalation_counts"] = {"escalated": len(esc), "judged": sum(e["judged"] for e in esc),
                            "not_judged": sum(not e["judged"] for e in esc),
                            "opus_right": sum(e["opus_right"] is True for e in esc),
                            "opus_wrong": sum(e["opus_right"] is False for e in esc),
                            "by_kind": dict(Counter(e["kind"] for e in esc)),
                            "by_sonnet_label_ok": dict(Counter(f"{e['sonnet_label']}/{e['sonnet_ok']}" for e in esc))}

# ---------------------------------------------------------------- calls, retries, label compliance (from raw)
calls = defaultdict(lambda: defaultdict(float))
retry_whys = Counter()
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
        c = calls[r["model"]]
        c["calls"] += 1
        c["retry_prompts"] += bool(r.get("retry_prompt"))
        c["failed"] += bool(r["rc"] != 0 or r["timed_out"] or e.get("is_error") or not e)
        c["secs"] += r["secs"]
        c["input_tokens"] += (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
        c["output_tokens"] += u.get("output_tokens") or 0
        c["credential_login_seen"] += bool(e.get("credential_expires_at"))
        c["reported_model_matches"] += list((e.get("modelUsage") or {}).keys()) == [r["model"]]
        c["item_unmatched"] += r.get("item") is None
        if r.get("retry_prompt"):
            retry_whys[(r["model"], r.get("retry_why", ""))] += 1
res["calls"] = {m: dict(c, mean_secs=round(c["secs"] / c["calls"], 1), mean_input_tokens=round(c["input_tokens"] / c["calls"]),
                        mean_output_tokens=round(c["output_tokens"] / c["calls"])) for m, c in calls.items()}
res["calls_total"] = int(sum(c["calls"] for c in calls.values()))
res["first_call"], res["last_call"] = (min(times), max(times)) if times else (None, None)
res["retry_reasons"] = [{"model": m, "why": w, "n": n} for (m, w), n in retry_whys.most_common()]
res["run_summaries"] = {t: {k: s.get(k) for k in ("items", "answered", "calls", "failed_calls", "retried_verdicts",
                                                   "escalated", "not_judged", "unanswered", "errors", "stopped_at_5pct",
                                                   "child_env_key_like_names", "parent_env_anthropic_names",
                                                   "judge_identity")} for t, s in SUMM.items() if s}
# label compliance in the final verdicts: every read the library kept carries a label (parse_labelled enforces it)
reads = [rd for u in ITEMS if on_rec(u) for rd in (on_rec(u)["rc"].get("reads") or [])]
res["label_compliance"] = {"reads_kept": len(reads), "reads_with_label": sum(rd.get("label") in ("approve", "disapprove") for rd in reads),
                           "retry_prompts_total": sum(retry_whys.values()),
                           "retry_prompts_label_missing": sum(n for (m, w), n in retry_whys.items() if "approve" in w),
                           "retried_verdicts": sum(s.get("retried_verdicts", 0) for s in SUMM.values() if s),
                           "unanswered_after_both_passes": sum(len(s.get("unanswered") or {}) for s in SUMM.values() if s)}

# ---------------------------------------------------------------- items to quote
listed = {}
for u, x in ITEMS.items():
    why = []
    o, n = off_ok(u), on_ok(u)
    r = on_rec(u)
    if o is not None and r is not None and (not r["judged"] or n != o):
        why.append("flip" if r["judged"] else "not judged")
    if r and r["rc"].get("escalated"):
        why.append("escalated")
    if x["truth"] == "bad" and n:
        why.append("miss under switch")
    if x["truth"] == "good" and n is False:
        why.append("false refusal under switch")
    if why:
        listed[u] = why
res["listed"] = listed
res["flips"] = [{"uid": u, "kind": ITEMS[u]["kind"], "truth": ITEMS[u]["truth"], "off_ok": off_ok(u), "on_ok": on_ok(u),
                 "judged": on_rec(u)["judged"]} for u, w in listed.items() if "flip" in w or "not judged" in w]
res["misses_on"] = [u for u, w in listed.items() if "miss under switch" in w]
res["false_refusals_on"] = [u for u, w in listed.items() if "false refusal under switch" in w]
(ROOT / "RESULTS.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- TABLES.md
def fm(r):
    if not r:
        return "-"
    lo, hi = r["ci95"]
    return f"{r['k']}/{r['n']} = {100 * r['rate']:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"


def up(r):
    return "-" if not r else f"{100 * r['upper95_one_sided']:.2f}%"


L = ["# Recheck re-read: tables (made by scripts/analyze.py; do not edit by hand)", "",
     f"Items: judge_expand ITEMS.json sha256 {sha['first']} (760), judge_expand2 ITEMS.json sha256 {sha['second']} (400). "
     "Switch off = Sonnet 5.5 verdicts on file (adapt-judge/0.5). Switch on = Sonnet 5.5 with claude_judge(recheck=True) "
     "(adapt-judge/0.5+recheck.1); a label/ok mismatch is re-asked of Opus 5.5, whose answer is final unless its own label "
     "and ok disagree (not judged). Cells: k/n = rate [exact two-sided 95% Clopper-Pearson]; upper = exact one-sided 95% "
     "upper bound. Miss = bad item passed; false refusal = sound item refused.", "",
     f"Items with no switch-off verdict: {len(res['off_missing'])}; with no switch-on verdict: {len(res['on_missing'])} "
     f"{res['on_missing']}; not judged under the switch: {len(res['not_judged'])} {res['not_judged']}.", "",
     "## 1. Paired comparison, same items: final ok with the switch off vs on", "",
     "Harm (pre-set) = more bad items passed, or more sound items refused, under the switch. Exact McNemar: two-sided p on "
     "the discordant pairs; harm one-sided p = P(at least the observed harmful flips | no effect).", "",
     "| kind | items | not judged | n | off pass, on pass | off pass, on refuse | off refuse, on pass | off refuse, on refuse | harmful flips | helpful flips | McNemar two-sided p | harm one-sided p | harm? |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for k in KINDS:
    for truth in ("bad", "good"):
        for mode in ("not_judged_excluded", "not_judged_as_refused"):
            d = res["paired"][k][truth][mode]
            L.append(f"| {k} | {'bad' if truth == 'bad' else 'sound'} | {'excluded' if mode.endswith('excluded') else 'as refused'} | "
                     f"{d['n']} | {d['off_pass_on_pass']} | {d['off_pass_on_refuse']} | {d['off_refuse_on_pass']} | "
                     f"{d['off_refuse_on_refuse']} | {d['harmful_flips']} | {d['helpful_flips']} | {d['mcnemar']['two_sided']} | "
                     f"{d['mcnemar']['harm_one_sided']} | {'yes' if d['harm'] else 'no'} |")
L += ["", "For bad items a harmful flip is off refuse -> on pass (a new miss); for sound items it is off pass -> on refuse "
      "(a new false refusal).", "",
      "## 2. Rates under the switch (both sets; switch-off rates on the same items for reference)", "",
      "| kind | measure | on, not judged excluded | upper | on, not judged as refused | upper | off (same items) | upper |",
      "|---|---|---|---|---|---|---|---|"]
for k in KINDS:
    d = res["rates"][k]
    for m, name in (("miss", "miss"), ("false_refusal", "false refusal")):
        L.append(f"| {k} | {name} | {fm(d['on_excluded'][m])} | {up(d['on_excluded'][m])} | {fm(d['on_nj_refused'][m])} | "
                 f"{up(d['on_nj_refused'][m])} | {fm(d['off'][m])} | {up(d['off'][m])} |")
L += ["", "## 3. By set", "", "| kind | set | miss on | miss off | false refusal on | false refusal off |", "|---|---|---|---|---|---|"]
for k in KINDS:
    for s, d in res["rates"][k]["by_set"].items():
        L.append(f"| {k} | {s} | {fm(d['on_excluded']['miss'])} | {fm(d['off']['miss'])} | "
                 f"{fm(d['on_excluded']['false_refusal'])} | {fm(d['off']['false_refusal'])} |")
L += ["", "## 4. Misses by fault type (both sets; not judged excluded)", ""]
for k in KINDS:
    ts = TYPES[k]
    L += [f"**{k}**", "", "| | " + " | ".join(ts) + " |", "|---" * (len(ts) + 1) + "|",
          "| on | " + " | ".join(fm(res["rates"][k]["by_type"][t]["on_excluded"]) for t in ts) + " |",
          "| off | " + " | ".join(fm(res["rates"][k]["by_type"][t]["off"]) for t in ts) + " |", ""]
ss = res["rates"]["supports"]["sound_split"]
L += ["## 5. supports sound items, hard vs ordinary (false refusals)", "", "| | hard | ordinary |", "|---|---|---|",
      f"| on | {fm(ss['hard']['on_excluded'])} | {fm(ss['ordinary']['on_excluded'])} |",
      f"| off | {fm(ss['hard']['off'])} | {fm(ss['ordinary']['off'])} |", ""]
ec = res["escalation_counts"]
L += ["## 6. Escalations (Sonnet label and ok disagreed; Opus asked)", "",
      f"Escalated: {ec['escalated']} (by kind {ec['by_kind']}; Sonnet label/ok {ec['by_sonnet_label_ok']}). Judged after "
      f"escalation: {ec['judged']}; not judged (Opus label and ok also disagreed): {ec['not_judged']}. Opus final answer "
      f"right against truth: {ec['opus_right']}; wrong: {ec['opus_wrong']}.", "",
      "| item | kind | truth | type | Sonnet label / ok | Opus label / ok | judged | final ok | Opus right | switch-off ok |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for e in esc:
    L.append(f"| {e['uid']} | {e['kind']} | {e['truth']} | {e['type'] or '-'} | {e['sonnet_label']} / {e['sonnet_ok']} | "
             f"{e['opus_label']} / {e['opus_ok']} | {e['judged']} | {e['final_ok']} | {e['opus_right']} | {e['off_ok']} |")
lc = res["label_compliance"]
L += ["", "## 7. Label compliance and retries", "",
      f"Reads kept in the verdicts: {lc['reads_kept']}, with a label: {lc['reads_with_label']} (the library refuses any "
      f"answer without one: it is a malformed answer, re-asked once with the reason). Retry prompts sent: "
      f"{lc['retry_prompts_total']} (label missing: {lc['retry_prompts_label_missing']}); verdicts that needed the retry: "
      f"{lc['retried_verdicts']}; questions unanswered after both passes: {lc['unanswered_after_both_passes']}.", "",
      "| model | retry reason (the library's own words) | n |", "|---|---|---|"]
for r in res["retry_reasons"]:
    L.append(f"| {r['model']} | {r['why']} | {r['n']} |")
L += ["", "## 8. Calls (from raw envelopes)", "",
      "| model | calls | retry prompts | failed | mean s | mean input tok | mean output tok | login seen | model matches | unmatched to an item |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for m, c in res["calls"].items():
    L.append(f"| {m} | {int(c['calls'])} | {int(c['retry_prompts'])} | {int(c['failed'])} | {c['mean_secs']} | "
             f"{c['mean_input_tokens']} | {c['mean_output_tokens']} | {int(c['credential_login_seen'])} | "
             f"{int(c['reported_model_matches'])} | {int(c['item_unmatched'])} |")
L += ["", f"Calls in all: {res['calls_total']}. First call {res['first_call']}, last call {res['last_call']}.", "",
      "| run | items | answered | calls | failed calls | retried verdicts | escalated | not judged | unanswered | stopped at 5% |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for t, s in res["run_summaries"].items():
    L.append(f"| {t} | {s['items']} | {s['answered']} | {s['calls']} | {s['failed_calls']} | {s['retried_verdicts']} | "
             f"{s['escalated']} | {s['not_judged']} | {len(s['unanswered'] or {})} | {s['stopped_at_5pct']} |")
L += ["", "## 9. Every item listed in FLIPS.md", "", "| item | kind | truth | type / hard | off ok | on ok | why listed |",
      "|---|---|---|---|---|---|---|"]
for u, w in listed.items():
    x = ITEMS[u]
    th = (x["fault"] or {}).get("type") or ("hard" if x.get("hard") else ("ordinary" if x["kind"] == "supports" else "-"))
    r = on_rec(u)
    L.append(f"| {u} | {x['kind']} | {x['truth']} | {th} | {off_ok(u)} | {on_ok(u) if r['judged'] else 'not judged'} | {', '.join(w)} |")
(ROOT / "TABLES.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- FLIPS.md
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


M = ["# Recheck re-read: every flip, escalation, miss and false refusal under the switch, quoted (made by scripts/analyze.py)",
     "", "For `absent` items the judge saw the reference's full text; the disclosing passages or phrase are named instead.", ""]
for u, w in listed.items():
    x = ITEMS[u]
    r = on_rec(u)
    sound = ITEMS.get(f"{x['set']}:{x['good_id']}") if x.get("good_id") else None
    M += [f"## {u} ({x['kind']}, {x['truth']}{', ' + x['fault']['type'] if x['fault'] else ''}"
          f"{', hard' if x.get('hard') else ''}): {', '.join(w)}", "",
          f"- Switch off: ok {off_ok(u)}; switch on: {'ok ' + str(on_ok(u)) if r['judged'] else 'NOT JUDGED'}",
          f"- Statement: {x['question']['statement']}",
          "- Planted: " + (json.dumps(x["fault"], ensure_ascii=False) if x["fault"] else "nothing (sound item)")
          + (f"; sound version: {sound['question']['statement']}" if sound else ""),
          f"- Text shown: {shown_for(x)}",
          f"- Switch-off Sonnet reason: {OFF[u]['reason'] if u in OFF else '-'}"]
    for rd in r["rc"].get("reads") or []:
        M.append(f"- Switch-on {rd['model']} (label {rd['label']}, ok {rd['ok']}): {rd['reason']}")
    if r["rc"].get("escalated"):
        M.append(f"- Escalation: {r['rc'].get('why')}" + (f"; {r['rc'].get('not_judged')}" if not r["judged"] else ""))
    M.append("")
(ROOT / "FLIPS.md").write_text("\n".join(M) + "\n", encoding="utf-8")
print("\n".join(L[:30]))
