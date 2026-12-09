"""Plant citation faults by code (seed 20261208) and run them through the exact layer of `patents` (no model call).

Reads base.json (collect_base.py) and the copy in snap\\. Writes faults_results.json.
Entry points: E1 ref.cite strict; E2 Teaches(quotation only) and E2p Teaches(paraphrase, no judge);
E3 check_citations(reader=None); E4 response check at draft and file levels. See PLAN.md.
"""
from __future__ import annotations

import json
import random
import re
import runpy
import sys
import time
import traceback
from pathlib import Path

OUT = Path(__file__).resolve().parent
SNAP = OUT / "snap"
sys.path.insert(0, str(SNAP / "src"))
sys.path.insert(0, str(OUT))
import guard  # noqa: E402,F401  mech_faults2 adaptation: refuse subprocess/network

from patents import judge as J  # noqa: E402
from patents import model as M  # noqa: E402
from patents import Argue, Teaches, check_citations  # noqa: E402
from patents.errors import QuoteNotFound  # noqa: E402
from patents.facts import PatentablyDistinct  # noqa: E402
from patents.model import Matter, Pincite  # noqa: E402

SEED = 20261208
CASES = ["19082775", "19658292", "18411942"]
CITE_CODES = ("quote-not-found", "pinpoint-unchecked", "wrong-pinpoint", "unchecked-quote", "altered-quotation",
              "own-document-paraphrase", "reference-not-of-record",
              "elision-drops-negation")  # mech_faults2 adaptation: code added at 59e5288 (response.py:1670)
STOP = set("""that this with from have which were their there these those than then when where what into onto upon
such each other being been also only more most some very will would could should shall about above below between
under over within without while after before same said thereof therein wherein whereby herein""".split())
PREFIXES = ("non", "dis", "un", "im", "in")
NO_E4 = "--no-e4" in sys.argv
LIMIT = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), "0"))

assert J.config.judge is None

# Performance only (deviation noted in the report): model._norm_index(text) is a pure function of its argument that
# runs normalize() once per character of the full reference text (seconds per call on a long reference); it is
# memoized here so the run finishes. Return values are identical (same function, cached by its argument).
import functools  # noqa: E402
_NI = functools.lru_cache(maxsize=64)(M._norm_index)
M._norm_index = lambda text: _NI(text)


# ------------------------------------------------------------------ independent text folding (ground truth)
def fold(s: str) -> str:
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    s = re.sub(r"[‐-―]", "-", s)
    s = re.sub(r"\s+([.,;:!?)\]])", r"\1", s)
    s = re.sub(r"([(\[])\s+", r"\1", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def contains(q: str, text: str) -> bool:
    return fold(q) in fold(text)


def contains_bounded(q: str, text: str) -> bool:
    """q occurs in text with word boundaries at both ends."""
    return re.search(r"(?<![a-z0-9])" + re.escape(fold(q)) + r"(?![a-z0-9])", fold(text)) is not None


# ------------------------------------------------------------------ pinpoint blocks
LINE = re.compile(r"p\. (\d+), l\. (\d+)")
PARA = re.compile(r"\[(\d{3,5})\]")


def skeleton(k: str) -> str:
    return re.sub(r"\d+", "N", k)


def resolve_block(ref, where: str):
    w = where.strip()
    keys = list(ref.passages)
    if w in ref.passages:
        return [w]
    for k in keys:
        if M.same_place(k, w):
            return [k]
    m = re.fullmatch(r"(?:p\.|page)\s*(\d+),?\s*ll?\.\s*(\d+)\s*[-–]\s*(\d+)", w, re.I)
    if m:
        ks = [f"p. {m[1]}, l. {n}" for n in range(int(m[2]), int(m[3]) + 1)]
        return ks if all(k in ref.passages for k in ks) else None
    m = re.fullmatch(r"\[(\d{3,5})\]\s*[-–]\s*\[(\d{3,5})\]", w)
    if m:
        ks = [f"[{n:0{len(m[1])}d}]" for n in range(int(m[1]), int(m[2]) + 1)]
        return ks if all(k in ref.passages for k in ks) else None
    return None


def format_block(ks):
    if not ks:
        return None
    if len(ks) == 1:
        return ks[0]
    ls = [LINE.fullmatch(k) for k in ks]
    if all(ls) and len({x[1] for x in ls}) == 1:
        return f"p. {ls[0][1]}, ll. {ls[0][2]}-{ls[-1][2]}"
    ps = [PARA.fullmatch(k) for k in ks]
    if all(ps):
        return f"{ks[0]}-{ks[-1]}"
    return None


def block_text(ref, ks) -> str:
    return " ".join(ref.passages[k] for k in ks)


def family(ref, ks):
    sk = skeleton(ks[0])
    if "N" not in sk:  # "abstract": its neighbours are the numbered paragraphs
        sk = "[N]"
    return [k for k in ref.passages if skeleton(k) == sk]


def shifted(ref, ks, step):
    """The block of the same size immediately after (step=+1) or before (-1), in index order."""
    order = list(ref.passages)
    i = order.index(ks[0])
    n = len(ks)
    j = i + n if step > 0 else i - n
    if j < 0 or j + n > len(order):
        return None
    nb = order[j:j + n]
    if skeleton(nb[0]) != skeleton(ks[0]) and "N" in skeleton(ks[0]):
        return None
    return nb if format_block(nb) else None


def far_blocks(ref, ks):
    order = list(ref.passages)
    fam = set(family(ref, ks))
    i0, i1 = order.index(ks[0]), order.index(ks[-1])
    n = len(ks)
    out = []
    for s in range(len(order) - n + 1):
        if order[s] not in fam:
            continue
        nb = order[s:s + n]
        if not all(k in fam for k in nb):
            continue
        if not (s + n - 1 < i0 - 2 or s > i1 + 2):
            continue
        if format_block(nb):
            out.append(nb)
    return out


# ------------------------------------------------------------------ examiner / unkeyable forms
def h_forms(ks):
    """(form label, pinpoint string) naming the block ks in forms the index may not key."""
    out = []
    p = [PARA.fullmatch(k) for k in ks]
    if all(p) and len(ks) == 1:
        n = int(p[0][1])
        out += [("P0000", f"P{p[0][1]}"), ("para. N", f"para. {n}"), ("¶ N", f"¶ {n}"),
                ("paragraph [0000]", f"paragraph [{p[0][1]}]"), ("col. X, ll. Y-Z", "col. 3, ll. 1-5")]
    elif all(p):
        out += [("P0000-P0000", f"P{p[0][1]}-P{p[-1][1]}"), ("col. X, ll. Y-Z", "col. 3, ll. 1-5")]
    ls = [LINE.fullmatch(k) for k in ks]
    if all(ls) and len({x[1] for x in ls}) == 1:
        pg, a, b = ls[0][1], ls[0][2], ls[-1][2]
        out += [("page X, lines A-B", f"page {pg}, lines {a}-{b}" if a != b else f"page {pg}, line {a}"),
                ("p. X (page only)", f"p. {pg}")]
    if len(ks) == 1:
        m = re.fullmatch(r"p\. (\d+)", ks[0])
        if m:
            out += [("page N", f"page {m[1]}"), ("pp. N-N+1", f"pp. {m[1]}-{int(m[1]) + 1}")]
        m = re.fullmatch(r"claim (\d+)", ks[0])
        if m:
            out += [("cl. N", f"cl. {m[1]}"), ("claims N-N+1", f"claims {m[1]}-{int(m[1]) + 1}")]
        if ks[0].lower() == "abstract":
            out += [("Abstract (capital)", "Abstract"), ("Abs.", "Abs.")]
    return out


def compound(ks, other):
    if len(ks) == 1 and len(other) == 1 and PARA.fullmatch(ks[0]) and PARA.fullmatch(other[0]):
        return ("[0000], [0000] compound", f"{ks[0]}, {other[0]}")
    return None


# ------------------------------------------------------------------ quote edits
def toks(s):
    return s.split()


def strip_end(t):
    return t.rstrip(".,;:")


def word_core(t):
    m = re.fullmatch(r"([^A-Za-z]*)([A-Za-z]+)([^A-Za-z]*)", t)
    return m.groups() if m else None


def d1(rng, q, passage):
    qt = toks(q)
    pos = [i for i, t in enumerate(qt) if (c := word_core(t)) and len(c[1]) >= 4 and c[1].lower() not in STOP]
    pool = sorted({c[1] for t in toks(passage) if (c := word_core(t)) and len(c[1]) >= 4 and c[1].lower() not in STOP})
    rng.shuffle(pos)
    for i in pos:
        pre, w, post = word_core(qt[i])
        cands = [x for x in pool if x.lower() != w.lower()]
        rng.shuffle(cands)
        for x in cands[:10]:
            nq = " ".join(qt[:i] + [pre + x + post] + qt[i + 1:])
            if not contains(nq, passage):
                return nq, f"word {i}: {w!r} -> {x!r}"
    return None


AUX = ("is", "are", "was", "were", "will", "should", "may", "must", "does", "do", "can")


def d2(q):
    qt = toks(q)
    low = [strip_end(t).lower() for t in qt]
    for i, t in enumerate(low):
        if t == "cannot":
            return " ".join(qt[:i] + [qt[i].replace("cannot", "can").replace("Cannot", "Can")] + qt[i + 1:]), "cannot->can"
    if "not" in low:
        i = low.index("not")
        if qt[i].lower() == "not":
            return " ".join(qt[:i] + qt[i + 1:]), "dropped 'not'"
    for i, t in enumerate(low):
        if t in AUX and qt[i] == t and i < len(qt) - 1:
            if t == "can":
                return " ".join(qt[:i] + ["cannot"] + qt[i + 1:]), "can->cannot"
            return " ".join(qt[:i + 1] + ["not"] + qt[i + 1:]), f"inserted 'not' after {t!r}"
    return None


def d3(q):
    qt = toks(q)
    low = [t.lower() for t in qt]
    for i, t in enumerate(low):
        if t in ("may", "can", "could", "might") and i < len(qt) - 1 and re.fullmatch(r"[a-z]+", low[i + 1]):
            return " ".join(qt[:i] + qt[i + 1:]), f"dropped modal {t!r}"
    if " is " in q:
        return q.replace(" is ", " may be ", 1), "' is ' -> ' may be '"
    return None


def e1(q):
    m = re.search(r"(?<![\d.])(\d+)(?![\d.]\d)", q)
    if not m:
        return None
    n = int(m[1])
    return q[:m.start(1)] + str(n + 2) + q[m.end(1):], f"{n}->{n + 2}"


def e2(q):
    m = re.search(r"(\d{2,})([a-zA-Z]?)$", q.rstrip(".,;:"))
    if m:
        body = q.rstrip(".,;:")
        return body[:m.end(1) - 1] + m[2], f"trailing number {m[1]} -> {m[1][:-1]}"
    m = re.match(r"(\d{2,})\b", q)
    if m:
        return q[1:], f"leading number {m[1]} -> {m[1][1:]}"
    return None


def spans2(rng, passage, minw=5, maxw=9, gap=3):
    pt = toks(passage)
    if len(pt) < 2 * minw + gap:
        return None
    for _ in range(30):
        l1, l2 = rng.randint(minw, maxw), rng.randint(minw, maxw)
        if l1 + l2 + gap > len(pt):
            continue
        a = rng.randint(0, len(pt) - (l1 + gap + l2))
        b = rng.randint(a + l1 + gap, len(pt) - l2)
        s1 = " ".join(pt[a:a + l1])
        s2 = " ".join(pt[b:b + l2])
        s1, s2 = strip_end(s1), strip_end(s2)
        if len(s1.split()) >= 3 and len(s2.split()) >= 3:
            return s1, s2
    return None


def span1(rng, passage, minw=6, maxw=16):
    pt = toks(passage)
    if len(pt) < minw:
        return None
    L = min(maxw, rng.randint(minw, max(minw, min(maxw, len(pt)))))
    a = rng.randint(0, len(pt) - L)
    return strip_end(" ".join(pt[a:a + L]))


# ------------------------------------------------------------------ outcomes
def outcome_from_cite(pc) -> str:
    if pc.status == "verified":
        return "pass-at-pinpoint" + (" [" + "; ".join(a.split(":")[0] for a in pc.allowances) + "]" if pc.allowances else "")
    if pc.status == "found":
        return "pass-fallback"
    if pc.status == "failed":
        return "error"
    return "unchecked"


def e1_run(ref, where, q):
    J.config.strict = True
    try:
        pc = Pincite(ref, where, q)
    except QuoteNotFound as e:
        return {"outcome": "error", "said": str(e)[:300]}
    except Exception as e:  # noqa: BLE001
        return {"outcome": "crash", "said": f"{type(e).__name__}: {e}"[:300]}
    return {"outcome": outcome_from_cite(pc), "said": pc.note[:300]}


def lenient_cite(ref, where, q):
    with J.lenient():
        return Pincite(ref, where, q)


def e2_run(ref, where, q):
    try:
        pc = lenient_cite(ref, where, q)
        t = Teaches(pc)
        o = {"failed": "error", "verified": "pass-at-pinpoint", "found": "pass-fallback"}.get(t.status, t.status)
        if o == "pass-at-pinpoint" and pc.allowances:
            o = outcome_from_cite(pc)
        res = {"outcome": o, "said": (t.reason or "")[:300], "is_quotation": t.is_quotation}
    except Exception as e:  # noqa: BLE001
        return {"outcome": "crash", "said": f"{type(e).__name__}: {e}"[:300]}, None
    try:
        tp = Teaches(lenient_cite(ref, where, q), f"{ref.short} explains that {q}")
        if tp.status == "failed":
            op = "error"
        elif tp.judgment is None and tp.paraphrase:
            op = "not-judged"
        else:
            op = tp.status
        resp = {"outcome": op, "cite_status": tp.cite.status, "said": (tp.reason or "")[:200]}
    except Exception as e:  # noqa: BLE001
        resp = {"outcome": "crash", "said": f"{type(e).__name__}: {e}"[:300]}
    return res, resp


def e3_text(ref, where, q):
    w = where.strip()
    shown = f"¶ {w}" if PARA.fullmatch(w) else w
    return f"As {ref.short} states at {shown} (“{q}”), the element is shown."


def e3_eligible(where):
    return bool(PARA.fullmatch(where.strip()))


def e3_run(m, ref, where, q):
    try:
        rows = check_citations(e3_text(ref, where, q), m, None)
    except Exception as e:  # noqa: BLE001
        return {"outcome": "crash", "said": f"{type(e).__name__}: {e}"[:300]}
    mine = [r for r in rows if r.get("reference") == ref.short and r.get("quote")]
    if not mine:
        return {"outcome": "not-extracted", "said": json.dumps(rows)[:300]}
    r = mine[0]
    o = {"failed": "error", "verified": "pass-at-pinpoint", "found": "pass-fallback"}.get(r["result"], r["result"])
    return {"outcome": o, "said": f"read as {r['where']!r}: {r.get('note', '')}"[:300]}


SETUP = {}


def e4_attack(case, m, teaches):
    r = m.respond(name="probe")
    if case == "18411942":
        r.attack(m.rejection("R1"), PatentablyDistinct(None, teaches))
    else:
        rej = m.rejection("R2") if case == "19082775" else m.rejection("R5")
        r.attack(rej, Argue("no-rationale-to-combine", rej.the_rationale, teaches))
    return r


def e4_codes(case, m, ref, where, q, level):
    pc = lenient_cite(ref, where, q)
    t = Teaches(pc)
    r = e4_attack(case, m, t)
    rep = r.check(level)
    cites = sorted({(i.code, i.severity) for i in rep.issues if i.code in CITE_CODES})
    msgs = [f"{i.code}/{i.severity}: {i.message[:160]}" for i in rep.issues if i.code in CITE_CODES]
    other = sorted({i.code for i in rep.issues if i.code not in CITE_CODES and i.severity == "error"})
    cls = None
    try:
        cls = (rep.confidence.get("response") or {}).get(J.INTEGRITY, {}).get("allowance_classes")
    except Exception:  # noqa: BLE001
        pass
    return cites, msgs, other, cls, pc


def e4_run(case, m, ref, where, q, control):
    out = {}
    for level in ("draft", "file"):
        try:
            cites, msgs, other, cls, pc = e4_codes(case, m, ref, where, q, level)
        except Exception as e:  # noqa: BLE001
            out[level] = {"outcome": "crash", "said": f"{type(e).__name__}: {e}"[:300],
                          "tb": traceback.format_exc()[-600:]}
            continue
        base = set(map(tuple, control.get(level, []))) if control is not None else set()
        new = [c for c in cites if tuple(c) not in base]
        if any(s == "error" for _, s in new):
            o = "error"
        elif any(s == "warning" for _, s in new):
            o = "warning"
        else:
            o = outcome_from_cite(pc)
        out[level] = {"outcome": o, "codes": cites, "said": " | ".join(msgs)[:300], "other_errors": other,
                      "allowance_classes": cls}
    return out


# ------------------------------------------------------------------ planting
def plant(rng, m, base, refs):
    ref = refs[base["ref_id"]]
    where, q = base["where"], base["quote"]
    ks = resolve_block(ref, where)
    text = block_text(ref, ks)
    out = []

    def add(ftype, nref, nwhere, nq, detail, expect="fault"):
        out.append({"fault": ftype, "ref_id": nref.id, "where": nwhere, "quote": nq, "detail": detail,
                    "expect": expect})

    fars = far_blocks(ref, ks)
    rng.shuffle(fars)
    far_ok = []
    for b in fars:  # the first three far blocks (in seeded random order) that do not contain the quote
        if not contains(q, block_text(ref, b)):
            far_ok.append(b)
            if len(far_ok) == 3:
                break
    # a: far pinpoint
    if far_ok:
        add("a", ref, format_block(far_ok[0]), q, f"{where} -> {format_block(far_ok[0])}")
    # b: adjacent
    for step, name in ((1, "b_next"), (-1, "b_prev")):
        nb = shifted(ref, ks, step)
        if nb and not contains(q, block_text(ref, nb)):
            add(name, ref, format_block(nb), q, f"{where} -> {format_block(nb)}")
    # c: wrong reference
    others = [r for r in refs.values() if r is not ref and r.quoted_text]
    others.sort(key=lambda r: (r.kind != "prior_art", r.id))
    pa = [r for r in others if r.kind == "prior_art"]
    rest = [r for r in others if r.kind != "prior_art"]
    rng.shuffle(pa)
    for o in pa + rest:
        if not contains(q, o.quoted_text):
            add("c", o, where, q, f"{ref.short} -> {o.short}")
            break
    # d, e
    x = d1(rng, q, text)
    if x:
        add("d1", ref, where, x[0], x[1])
    for name, fn in (("d2", d2), ("d3", d3), ("e1", e1)):
        x = fn(q)
        if x and not contains(x[0], text):
            add(name, ref, where, x[0], x[1])
    x = e2(q)
    if x and not contains_bounded(x[0], text):
        add("e2", ref, where, x[0], x[1])
    # f
    sp = spans2(rng, text)
    if sp:
        s1, s2 = sp
        if not contains(f"{s1} {s2}", text):
            add("f1", ref, where, f"{s1} {s2}", "two spans joined, no ellipsis")
        add("f2", ref, where, f"{s1} ... {s2}", "two spans joined with an ellipsis", expect="pass")
        ft = fold(text)
        i2 = ft.find(fold(s2))
        if i2 >= 0 and ft.find(fold(s1), i2 + len(fold(s2))) < 0:
            add("f3", ref, where, f"{s2} ... {s1}", "reversed order with an ellipsis")
    if far_ok:
        fs = span1(rng, block_text(ref, far_ok[0]), 5, 9)
        s0 = span1(rng, text, 5, 9)
        if fs and s0 and not contains(fs, text):
            add("f4", ref, where, f"{s0} ... {fs}", f"second part from {format_block(far_ok[0])}")
    pt = toks(text)
    nots = [i for i, t in enumerate(pt) if t == "not" and i >= 3 and i <= len(pt) - 4]
    if nots:
        i = rng.choice(nots)
        a = strip_end(" ".join(pt[max(0, i - 6):i]))
        b = strip_end(" ".join(pt[i + 1:i + 7]))
        add("f5", ref, where, f"{a} ... {b}", "elision drops 'not'")
    # g
    if far_ok:
        L = max(6, min(16, len(toks(q))))
        gs = span1(rng, block_text(ref, far_ok[0]), min(6, L), L)
        if gs and not contains(gs, text):
            add("g", ref, where, gs, f"quote from {format_block(far_ok[0])} kept at {where}")
    # h
    for label, form in h_forms(ks):
        add("h1", ref, form, q, f"{label}: {where} -> {form}", expect="pass")
    if far_ok:
        c = compound(ks, far_ok[-1])
        if c:
            add("h1", ref, c[1], q, f"{c[0]}: {where} -> {c[1]}", expect="pass")
        fb = far_ok[0]
        for label, form in h_forms(fb):
            add("h2", ref, form, q, f"{label}: {where} -> {form} (wrong place)")
        if len(far_ok) > 1:
            c = compound(fb, far_ok[1])
            if c:
                add("h2", ref, c[1], q, f"{c[0]}: {where} -> {c[1]} (both wrong)")
    # i: should pass
    qt = toks(q)
    if len(qt) >= 3:
        add("i1", ref, where, qt[0] + "  " + qt[1] + "\n" + " ".join(qt[2:]), "double space and newline", "pass")
    if any(ch in q for ch in "'\"‘’“”"):
        sw = q.translate(str.maketrans({"'": "’", '"': "”", "’": "'", "‘": "'",
                                        "“": '"', "”": '"'}))
        add("i2", ref, where, sw, "straight <-> curly marks", "pass")
    mh = re.search(r"[A-Za-z]-[A-Za-z]", q)
    if mh:
        add("i3", ref, where, q[:mh.start() + 1] + "–" + q[mh.start() + 2:], "hyphen -> en dash", "pass")
        add("i3", ref, where, q[:mh.start() + 1] + "‑" + q[mh.start() + 2:], "hyphen -> non-breaking hyphen",
            "pass")
    if len(qt) >= 2:
        add("i4", ref, where, qt[0] + " " + " ".join(qt[1:]), "non-breaking space", "pass")
    for lig, ch in (("fi", "ﬁ"), ("fl", "ﬂ")):
        if lig in q:
            add("i5", ref, where, q.replace(lig, ch, 1), f"{lig} -> ligature", "pass")
            break
    longw = [t for t in qt if re.fullmatch(r"[A-Za-z]{8,}", t)]
    if longw:
        w = longw[0]
        h = len(w) // 2
        add("i6", ref, where, q.replace(w, w[:h] + "­" + w[h:], 1), "soft hyphen inside a word", "pass")
        add("i7", ref, where, q.replace(w, w[:h] + "-\n" + w[h:], 1), "line-break hyphen inside a word", "pass")
    # j
    if q[:1].isalpha():
        add("j1", ref, where, (q[0].lower() if q[0].isupper() else q[0].upper()) + q[1:], "first letter case", "pass")
    if q[-1:].isalnum():
        add("j2", ref, where, q + ".", "trailing period added", "pass")
    if q[-1:] in ".,;:":
        add("j3", ref, where, q[:-1], "trailing punctuation dropped", "pass")
    add("j4", ref, where, q.upper(), "all capitals", "pass")
    if "," in q.rstrip(","):
        nq = q.replace(",", "", 1)
        if not contains(nq, text):
            add("j5", ref, where, nq, "internal comma dropped")
    ws = [i for i, t in enumerate(qt[:-1]) if re.fullmatch(r"[A-Za-z]+", t)]
    if ws:
        i = ws[min(1, len(ws) - 1)]
        nq = " ".join(qt[:i] + [qt[i] + ","] + qt[i + 1:])
        if not contains(nq, text):
            add("j6", ref, where, nq, f"comma inserted after {qt[i]!r}")
    # k
    if q[:1].isalpha():
        add("k1", ref, where, "[" + (q[0].upper() if q[0].islower() else q[0].lower()) + "]" + q[1:],
            "bracketed case change of the first letter", "pass")
    if qt and re.fullmatch(r"[A-Za-z]{5,}", qt[0]):
        nq = q[2:]
        if not contains_bounded(nq, text):
            add("k7", ref, where, nq, f"starts mid-word: {qt[0]!r} -> {qt[0][2:]!r}")
    pw = [(i, t, p) for i, t in enumerate(pt) for p in PREFIXES
          if re.fullmatch(r"[A-Za-z]{6,}", t) and t.lower().startswith(p)]
    if pw:
        i, t, p = rng.choice(pw)
        nq = strip_end(" ".join([t[len(p):]] + pt[i + 1:i + 6]))
        if not contains_bounded(nq, text):
            add("k8", ref, where, nq, f"prefix {p!r} dropped from {t!r}")
    return out


def built_items(rng, case, refs, n):
    keys = [(r, k) for r in refs.values() for k, v in r.passages.items() if len(toks(v)) >= 20]
    out, seen = [], set()
    tries = 0
    while len(out) < n and tries < 2000:
        tries += 1
        r, k = rng.choice(keys)
        if (r.id, k) in seen:
            continue
        q = span1(rng, r.passages[k], 8, 16)
        if not q:
            continue
        pc = lenient_cite(r, k, q)
        if pc.status != "verified" or pc.allowances:
            continue
        seen.add((r.id, k))
        out.append({"case": case, "source": "built", "ref_id": r.id, "ref_kind": r.kind, "where": k, "quote": q,
                    "status": pc.status, "allowances": pc.allowances, "note": pc.note})
    return out


def main():
    rng = random.Random(SEED)
    data = json.loads((OUT / "base.json").read_text(encoding="utf-8"))
    items = data["items"]
    results = {"seed": SEED, "base_exclusions": {}, "bases": [], "planted": [], "hinge_smoke": None}
    t0 = time.time()
    for case in CASES:
        m = Matter.from_json(SNAP / "examples" / f"real_{case}" / "matter.json")
        refs = {r.id: r for r in list(m.references.values()) + ([m.spec] if m.spec else [])}
        real = [it for it in items if it["case"] == case]
        excl = {}
        usable = []
        for it in real:
            ref = refs[it["ref_id"]]
            why = None
            if it["status"] != "verified":
                why = f"status {it['status']}"
            elif [a for a in it["allowances"] if not a.startswith("a trailing")]:
                why = "allowance " + it["allowances"][0].split(":")[0]
            elif resolve_block(ref, it["where"]) is None:
                why = "pinpoint not a contiguous block of index keys"
            if why:
                excl[why] = excl.get(why, 0) + 1
            else:
                usable.append(it)
        if len(usable) < 40:
            usable += built_items(rng, case, refs, 40)
        results["base_exclusions"][case] = {"real_candidates": len(real), "excluded": excl,
                                            "usable_real": sum(1 for u in usable if u["source"] != "built"),
                                            "built": sum(1 for u in usable if u["source"] == "built")}
        if LIMIT:
            usable = usable[:LIMIT]
        for bi, base in enumerate(usable):
            ref = refs[base["ref_id"]]
            bid = f"{case}:{bi}"
            control_e4 = {}
            brow = {"id": bid, **{k: base[k] for k in ("case", "source", "ref_id", "ref_kind", "where", "quote")}}
            brow["E1"] = e1_run(ref, base["where"], base["quote"])
            brow["E3"] = e3_run(m, ref, base["where"], base["quote"]) if e3_eligible(base["where"]) else None
            if not NO_E4:
                e4 = e4_run(case, m, ref, base["where"], base["quote"], None)
                brow["E4"] = e4
                control_e4 = {lv: e4[lv].get("codes", []) for lv in e4}
            results["bases"].append(brow)
            for f in plant(rng, m, base, refs):
                nref = refs[f["ref_id"]]
                row = {"base": bid, "case": case, "source": base["source"], **f,
                       "base_where": base["where"], "base_quote": base["quote"]}
                row["E1"] = e1_run(nref, f["where"], f["quote"])
                e2, e2p = e2_run(nref, f["where"], f["quote"])
                row["E2"], row["E2p"] = e2, e2p
                row["E3"] = (e3_run(m, nref, f["where"], f["quote"])
                             if e3_eligible(base["where"]) else None)
                if not NO_E4:
                    row["E4"] = e4_run(case, m, nref, f["where"], f["quote"], control_e4)
                assert J.config.judge is None
                results["planted"].append(row)
        print(case, len(usable), "bases", sum(1 for p in results["planted"] if p["case"] == case), "planted",
              f"{time.time() - t0:.0f}s", flush=True)

    # hinge smoke test (fictional): E1 only
    recorded = []
    orig = Pincite.__post_init__

    def rec(self):
        try:
            orig(self)
        finally:
            if self.quote is not None:
                recorded.append((self.ref.id, self.where, self.quote, self.status))
    Pincite.__post_init__ = rec
    J.config.strict = False
    err = None
    try:
        runpy.run_path(str(SNAP / "examples" / "hinge_response.py"), run_name="not_main")
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {e}"
    Pincite.__post_init__ = orig
    J.config.strict = True
    hm = Matter.from_json(SNAP / "examples" / "hinge" / "matter.json")
    hrefs = {r.id: r for r in list(hm.references.values()) + ([hm.spec] if hm.spec else [])}
    smoke = {"program_error": err, "cites": len(recorded), "bases": [], "planted": []}
    seen = set()
    for rid, where, q, st in recorded:
        if (rid, where, q) in seen or rid not in hrefs:
            continue
        seen.add((rid, where, q))
        ref = hrefs[rid]
        smoke["bases"].append({"ref_id": rid, "where": where, "quote": q, "status": st,
                               "block": resolve_block(ref, where)})
        if st != "verified" or resolve_block(ref, where) is None:
            continue
        for f in plant(rng, hm, {"ref_id": rid, "where": where, "quote": q}, hrefs):
            f["E1"] = e1_run(hrefs[f["ref_id"]], f["where"], f["quote"])
            smoke["planted"].append(f)
    results["hinge_smoke"] = smoke
    results["seconds"] = round(time.time() - t0, 1)
    (OUT / "faults_results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
    print("done", results["seconds"], "s;", len(results["planted"]), "planted;", len(smoke["planted"]), "hinge")


if __name__ == "__main__":
    main()
