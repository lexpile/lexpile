"""The part of loading that needs a reader: prose in the office action.

The pack gives most of the record as structured fields (claims, the pipeline's
list of rejections, the element table). Some things exist only as prose in the
action: the stated reason to combine, "rejected on the same grounds as claim 1",
the separate issues under sections 101 and 112, what the examiner concedes a
reference lacks, the Response to Arguments, allowable subject matter. Reading
those is a model's job, not a regular expression's.

``read_action(reader, ...)`` asks a reader narrow questions, one per call, each
shown only the part of the action it needs (one rejection's paragraphs, one
element-table row's words), and assembles the answers into one reading. A
reader is any callable that takes a prompt and returns JSON (a dict, or text of
one), in the style of ``exegize``'s reader. A saved reading in the same schema
(``action.reading.json``) can stand in for the calls. ``hold(reading, ...)`` holds the reading to the action's
own words by code: every ``quote`` must be found in the action text, every
claim element must be the claim's exact wording, every ``unmapped_part`` must
be a slice of its element. Whatever fails is dropped and listed, never repaired.
"""
from __future__ import annotations

import json
import re
from typing import Callable

from ..model import normalize

GROUNDS = ("102", "103", "112a", "112b", "101", "odp", "objection", "other")
STATUSES = ("rejected", "allowed", "objected-allowable", "withdrawn", "cancelled", "pending")
SCHEMA = "patents/action-reading@1"

RULES = ("Return JSON only. Every \"quote\" must be words copied exactly from the TEXT below. "
         "Record what the action says, including its mistakes; do not judge it; do not describe claim scope. "
         "Plain US English.")

# One narrow question per call. Each is shown only the part of the action it needs.
QUESTIONS = {
    "rationale": 'What reason to combine or modify references does this rejection state? Return '
                 '{"text": the reason, phrased to follow "the examiner asserts that", "quote": the examiner\'s '
                 'sentence} or null if it states none.',
    "relies_on": 'Does this rejection rely on findings made for other claims ("as set forth in claim 1 above"), '
                 'or reject a claim "on the same grounds as" / "for the same reasons as" another claim? Return '
                 '{"builds_on_claims": [claims whose earlier findings it relies on], "builds_on_quote": str or null, '
                 '"by_reference": [{"claim": n, "to": m, "quote": str}]}.',
    "concessions": 'Where does this rejection concede that a reference does not teach something? Return a list '
                   '[{"claim": n, "reference": name, "quote": the conceding words}] ([] if none).',
    "issues": 'List each separate issue this rejection or objection raises, one per entry: '
              '[{"id": short id, "claims": [...], "text": the issue in one plain sentence, "quote": the '
              'examiner\'s words for it}].',
    "pointers": 'The examiner wrote EXAMINER for the claim limitation ELEMENT. What does the examiner point to? '
                'Return {"where": the main pinpoint given ("Fig. 10", "[0086]", "claim 3") or "", '
                '"features": [{"feature": what is pointed to, as the examiner names it, "where": its pinpoint '
                'or "", "kind": "figure" or "text"}], "unmapped_part": exact words of ELEMENT the examiner points '
                'to nothing for, or null}. Quotes here must be copied from EXAMINER.',
    "mappings": 'This rejection sets the CLAIMS against a reference without an element table. For each claim, cut '
                'it into limitations (exact claim words) and say what the action sets against each: '
                '[{"claim": n, "element": exact claim words, "reference": name, "where": e.g. "claim 1", '
                '"features": [{"feature": matching words, "where": str, "kind": "text"}] ([] if nothing), '
                '"quote": the action\'s words for the pairing}].',
    "final": 'Is this action final? Return {"final": true|false, "quote": the words that say so, or null}.',
    "status": 'Which claims does this part of the action allow, call allowable if rewritten, or treat as '
              'withdrawn or cancelled? Return [{"claims": [...], "status": "allowed"|"objected-allowable"|'
              '"withdrawn"|"cancelled", "note": one sentence, "quote": str}].',
    "objections": 'List each objection (to claims, specification, title, abstract or drawings) in this part of the '
                  'action: [{"claims": [...], "text": one sentence, "quote": str, "cited": [each authority the '
                  'action cites for it, copied as written, e.g. "37 CFR 1.84(p)(5)", "MPEP 608.01(m)"; [] if none], '
                  '"target": what is objected to: "claims"|"specification"|"title"|"abstract"|"drawings"|'
                  '"amendment"|"papers", "quoted": [{"words": each string the examiner quotes from the '
                  'application, copied exactly, "place": the place the action names for it, e.g. "claim 10, lines 2 '
                  'and 3"}] ([] if none)}].',
    "interpretations": 'List each claim interpretation the action states (for example a limitation read under '
                       '35 U.S.C. 112(f)): [{"kind": "112f"|"other", "claims": [...], "limitation": exact claim '
                       'words, "quote": str}].',
    "arguments": 'If this part of the action answers arguments the applicant made earlier (Response to '
                 'Arguments), list them: {"arguments": [{"id": "A1", "rejection_ground": str, "scheme": the kind '
                 'of argument, "element_text": exact claim words or null, "summary": one sentence as the action '
                 'reports it}], "examiner_reply": [{"answers": "A1", "text": one sentence, "quote": str}]}. '
                 'Return null if there is no such section.',
}


def question(kind: str, text: str, **context) -> str:
    """The prompt for one narrow question."""
    ctx = "".join(f"{k.upper()}: {v}\n" for k, v in context.items())
    return f"{QUESTIONS[kind]}\n{RULES}\n{ctx}TEXT:\n{text}\n"


def _find(action: str, words: str) -> int:
    """Position of known words in the action, spacing ignored; -1 if absent."""
    toks = re.findall(r"\S+", words or "")[:12]
    if not toks:
        return -1
    m = re.search(r"\s+".join(re.escape(t) for t in toks), action)
    return m.start() if m else -1


def spans(action: str, rejections: list[dict], tail: str | None = None) -> tuple[dict[str, str], str]:
    """Each rejection's part of the action (its statement to the next statement), and the rest.

    The statements are the pipeline's structured ``text`` fields, located in
    the action; a rejection whose statement cannot be found gets the whole action.
    ``tail`` (lane REALSET): the first words of the first section after the last
    rejection ("Allowable Subject Matter ..."); when found after the last statement,
    the last rejection's part ends there and the tail goes to the rest.
    """
    found = sorted((pos, r["id"]) for r in rejections if (pos := _find(action, r.get("text", ""))) >= 0)
    stop = _find(action, tail) if tail else -1
    if not found or stop <= found[-1][0]:
        stop = len(action)
    out, rest_parts, prev = {}, [], 0
    for i, (pos, rid) in enumerate(found):
        rest_parts.append(action[prev:pos])
        end = found[i + 1][0] if i + 1 < len(found) else stop
        out[rid] = action[pos:end]
        prev = end
    rest_parts.append(action[prev:] if found else action)
    for r in rejections:
        out.setdefault(r["id"], action)
    return out, "".join(rest_parts)


def read_action(reader: Callable[[str], dict | list | str | None], action: str, claims: dict[int, str],
                rejections: list[dict], rows: list[dict], tail: str | None = None) -> dict:
    """Ask the narrow questions and assemble the answers into one reading (the side-file schema)."""
    def ask_(kind, text, **ctx):
        raw = reader(question(kind, text, **ctx))
        return json.loads(raw) if isinstance(raw, str) else raw

    part, rest = spans(action, rejections, tail)
    out: dict = {"schema": SCHEMA, "rejections": [], "row_notes": {}}
    by_claims = []
    for r in rejections:
        t = part[r["id"]]
        rec = {"id": r["id"], "ground": r["ground"], "statute": r.get("statute", ""), "claims": r["claims"],
               "references": r.get("references", []),
               "quote": t.split(". ")[0] + "." if t is not action else r.get("text", "")}
        if r["ground"] in ("102", "103", "odp"):
            if r["ground"] != "102":
                rec["rationale"] = ask_("rationale", t)
            rel = ask_("relies_on", t) or {}
            prior = [x["id"] for x in by_claims if set(rel.get("builds_on_claims") or []) & set(x["claims"])]
            rec["builds_on"] = prior[0] if prior else None
            rec["by_reference"] = rel.get("by_reference") or []
            rec["acknowledged_missing"] = ask_("concessions", t) or []
            if not any(row["ground_rejection"] == r["id"] for row in rows if "ground_rejection" in row) and \
                    not [row for row in rows if row.get("claim") in r["claims"]]:
                cl = "\n".join(f"{n}. {claims[n]}" for n in r["claims"] if n in claims)
                rec["mappings"] = ask_("mappings", t, claims=cl) or []
        else:
            rec["items"] = ask_("issues", t) or []
        by_claims.append(r)
        out["rejections"].append(rec)
    for row in rows:
        note = ask_("pointers", row["examiner_cite"], element=row["element"], examiner=row["examiner_cite"]) or {}
        out["row_notes"][row["id"]] = note
    fin = ask_("final", rest) or {}
    out["final"], out["final_quote"] = bool(fin.get("final")), fin.get("quote")
    out["claim_status"] = ask_("status", rest) or []
    for i, o in enumerate(ask_("objections", rest) or [], 1):
        out["rejections"].append({"id": f"X{i}", "ground": "objection", "statute": "", "claims": o.get("claims", []),
                                  "references": [], "quote": o.get("quote"),
                                  "items": [{"id": f"X{i}", "claims": o.get("claims", []), "text": o.get("text"),
                                             "quote": o.get("quote"), "cited": o.get("cited") or [],
                                             "target": o.get("target") or "", "quoted": o.get("quoted") or []}]})
    out["interpretations"] = ask_("interpretations", rest) or []
    args = ask_("arguments", rest)
    out["prior_rounds"] = [dict(round=1, **args)] if args else []
    out["not_expressible"] = []
    return out

def _hold_objection_fields(it: dict, rid: str, in_action, dropped: list) -> dict:
    """Lane OBJ: an objection item's cited / target / quoted, held to the action. A citation is kept only when it is
    in the action's words and reads as a citation; a quoted string only when the action holds it; a target only
    when it is one of OBJECTION_TARGETS. Nothing is repaired: what fails is left out and listed."""
    from ..model import OBJECTION_TARGETS, _quoted
    from ..rules import parse_citations
    keep = []
    for c in it.get("cited") or []:
        if isinstance(c, str) and in_action(c) and parse_citations(c):
            keep.append(c)
        else:
            dropped.append(f"{rid}: item {it.get('id')} cited {str(c)[:60]!r} is not a citation in the action; left out")
    it["cited"] = keep
    if it.get("target") and it["target"] not in OBJECTION_TARGETS:
        dropped.append(f"{rid}: item {it.get('id')} target {it['target']!r} is not one of {OBJECTION_TARGETS}; left out")
        it["target"] = ""
    keep = []
    for q in _quoted(it.get("quoted")):
        if in_action(q["words"]):
            keep.append(q)
        else:
            dropped.append(f"{rid}: item {it.get('id')} quoted {q['words'][:60]!r} is not in the action; left out")
    it["quoted"] = keep
    return it


def _other_statute_heading(item: dict, ground) -> str | None:
    """The statute an item names when it is another ground's heading, not an issue of this rejection: the item lists
    no claim, its words name 35 U.S.C. 101/102/103/112 and never this rejection's own section. Code only."""
    g = str(ground or "")[:3]
    if item.get("claims") or g not in ("101", "102", "103", "112"):
        return None
    words = " ".join(str(item.get(k) or "") for k in ("quote", "examiner_words"))
    named = set(re.findall(r"35\s*U\.?\s*S\.?\s*C\.?\s*(?:§+\s*)?(10[123]|112)\b", words))
    return sorted(named)[0] if named and g not in named else None


_PUB_NUMBER = re.compile(r"\b(?:US|U\.S\.)\s*(?:Pat(?:ent)?\.?\s*(?:No\.?\s*)?|PGPub\s*|Pub(?:lication)?\.?\s*"
                         r"(?:No\.?\s*)?)?(?:\d{4}\s*/\s*\d{7}|\d{11}|\d{1,2},?\d{3},?\d{3})\b", re.I)


def _reference_list_item(item: dict) -> bool:
    """Lane RECFIX C3 (real_18792139 R1 "prior-art-cited": "Reference of prior art Koga et al. (US 20220097633, …)"):
    an item that lists no claim and whose words are the action's list of references, or the standard "prior art made
    of record and not relied upon" sentence, is not an issue of the rejection. The words with the citations taken out
    must be no more than a few words, or name "prior art"/"of record". Code only."""
    if item.get("claims"):
        return False
    words = " ".join(str(item.get(k) or "") for k in ("quote", "examiner_words"))
    if re.search(r"prior\s+art\s+(?:made\s+)?of\s+record|made\s+of\s+record\s+and\s+not\s+relied\s+upon",
                 words, re.I):
        return True
    if not _PUB_NUMBER.search(words):
        return False
    rest = re.sub(r"\([^()]*\)", " ", _PUB_NUMBER.sub(" ", words))
    rest = re.sub(r"\bet\s+al\b\.?", " ", rest)
    left = re.findall(r"[A-Za-z]{3,}", rest)
    return len(left) <= 6 or bool(re.search(r"\bprior\s+art\b|\breferences?\s+(?:of|cited)\b", rest, re.I))


def hold(reading: dict, action_text: str, claims: dict[int, str], rows: dict[str, dict],
         rejection_ids: set[str]) -> tuple[dict, list[str]]:
    """Hold a reading to the action's words. Returns the kept reading and what was dropped.

    Nothing is repaired: an entry that fails a check is left out and listed.
    """
    flat = normalize(action_text)
    dropped: list[str] = []

    def in_action(q) -> bool:
        return isinstance(q, str) and q.strip() != "" and normalize(q) in flat

    def in_claim(words, n) -> bool:
        return isinstance(words, str) and n in claims and normalize(words) in normalize(claims[n])

    out = {k: v for k, v in reading.items() if k not in
           ("rejections", "row_notes", "claim_status", "interpretations", "prior_rounds", "not_expressible")}
    if out.get("final_quote") and not in_action(out["final_quote"]):
        dropped.append(f"final_quote not in the action: {out['final_quote'][:80]!r}")
        out["final_quote"] = None

    rejs = []
    for r in reading.get("rejections", []) or []:
        rid = r.get("id", "?")
        if r.get("ground") not in GROUNDS:
            dropped.append(f"{rid}: unknown ground {r.get('ground')!r}; rejection left out")
            continue
        if not in_action(r.get("quote")):
            dropped.append(f"{rid}: statement of rejection not found in the action; rejection left out: "
                           f"{str(r.get('quote'))[:80]!r}")
            continue
        r = dict(r)
        bad_claims = [c for c in r.get("claims", []) if c not in claims]
        if bad_claims:
            dropped.append(f"{rid}: claims {bad_claims} are not in the claim set; removed from the rejection")
            r["claims"] = [c for c in r.get("claims", []) if c in claims]
        keep = []
        for b in r.get("by_reference", []) or []:
            if in_action(b.get("quote")) and b.get("claim") in claims and b.get("to") in claims:
                keep.append(b)
            else:
                dropped.append(f"{rid}: by_reference {b.get('claim')}->{b.get('to')} not held: quote not in the "
                               f"action or claim unknown")
        r["by_reference"] = keep
        rat = r.get("rationale")
        if rat:
            if not in_action(rat.get("quote")) or not rat.get("text"):
                dropped.append(f"{rid}: rationale quote not found in the action; rationale left out: "
                               f"{str(rat.get('quote'))[:80]!r}")
                r["rationale"] = None
        keep = []
        for a in r.get("acknowledged_missing", []) or []:
            if in_action(a.get("quote")):
                keep.append(a)
            else:
                dropped.append(f"{rid}: acknowledged_missing quote not in the action: {str(a.get('quote'))[:80]!r}")
        r["acknowledged_missing"] = keep
        keep = []
        for it in r.get("items", []) or []:
            other = _other_statute_heading(it, r.get("ground"))
            if other:  # lane LOADFIX item 6 (real_18695072: the §103 heading read in as an item of the §101 rejection)
                dropped.append(f"{rid}: item {it.get('id')} names 35 U.S.C. {other}, not this §{r.get('ground')} "
                               f"rejection, and no claim (a heading or the statute's quotation read in as an "
                               f"issue); dropped: {str(it.get('quote'))[:80]!r}")
                continue
            if _reference_list_item(it):  # lane RECFIX C3: the action's list of references read in as an issue
                dropped.append(f"{rid}: item {it.get('id')} lists no claim and its words are a list of references "
                               f"(prior art of record), not an issue of this rejection; dropped: "
                               f"{str(it.get('quote'))[:80]!r}")
                continue
            if in_action(it.get("quote")) and it.get("text"):
                it = _hold_objection_fields(dict(it), rid, in_action, dropped) if r.get("ground") == "objection" else it
                keep.append(it)
            else:
                dropped.append(f"{rid}: item {it.get('id')} quote not in the action: {str(it.get('quote'))[:80]!r}")
        r["items"] = keep
        keep = []
        for mp in r.get("mappings", []) or []:
            if not in_claim(mp.get("element"), mp.get("claim")):
                dropped.append(f"{rid}: mapping element is not the wording of claim {mp.get('claim')}: "
                               f"{str(mp.get('element'))[:80]!r}")
            elif not in_action(mp.get("quote")):
                dropped.append(f"{rid}: mapping quote not in the action: {str(mp.get('quote'))[:80]!r}")
            else:
                keep.append(mp)
        r["mappings"] = keep
        if r.get("builds_on") and r["builds_on"] not in rejection_ids | {x.get("id") for x in reading.get("rejections", [])}:
            dropped.append(f"{rid}: builds_on {r['builds_on']!r} is not a rejection; left out")
            r["builds_on"] = None
        rejs.append(r)
    out["rejections"] = rejs

    notes = {}
    for rid, note in (reading.get("row_notes") or {}).items():
        if rid not in rows:
            dropped.append(f"row_notes: {rid} is not an element-table row")
            continue
        note = dict(note)
        up = note.get("unmapped_part")
        if up and normalize(up) not in normalize(rows[rid]["element"]):
            dropped.append(f"row_notes {rid}: unmapped_part is not a slice of the element: {up[:80]!r}")
            note["unmapped_part"] = None
        feats = []
        for f in note.get("features", []) or []:
            own = normalize(rows[rid].get("examiner_cite") or "")  # the row's own words (REAL, ET1 #5)
            if isinstance(f, dict) and f.get("feature") and own and normalize(f["feature"]) not in own                     and normalize(f["feature"]) in flat:
                dropped.append(f"row_notes {rid}: feature is in the action but not in the row's examiner words "
                               f"(kept, flagged): {str(f)[:80]}")
            if isinstance(f, dict) and f.get("feature") and normalize(f["feature"]) in flat:
                feats.append({"feature": f["feature"], "where": f.get("where", "") or "",
                              "kind": f.get("kind") if f.get("kind") in ("text", "figure") else "text"})
            else:
                dropped.append(f"row_notes {rid}: feature not in the row's examiner words: {str(f)[:80]}")
        note["features"] = feats
        notes[rid] = note
    missing = sorted(set(rows) - set(notes), key=lambda x: (len(x), x))
    if missing:
        dropped.append(f"row_notes: no note for element-table rows {missing}")
    out["row_notes"] = notes

    out["claim_status"] = []
    for s in reading.get("claim_status", []) or []:
        if s.get("status") in STATUSES and in_action(s.get("quote")):
            out["claim_status"].append(s)
        else:
            dropped.append(f"claim_status {s.get('claims')}: bad status or quote not in the action")
    out["interpretations"] = []
    for i in reading.get("interpretations", []) or []:
        if in_action(i.get("quote")) and all(in_claim(i.get("limitation"), c) for c in i.get("claims", [])[:1]):
            out["interpretations"].append(i)
        else:
            dropped.append(f"interpretation {str(i.get('limitation'))[:60]!r}: quote or limitation not held")
    out["prior_rounds"] = []
    for rnd in reading.get("prior_rounds", []) or []:
        rnd = dict(rnd)
        replies = []
        for e in rnd.get("examiner_reply", []) or []:
            if in_action(e.get("quote")):
                replies.append(e)
            else:
                dropped.append(f"prior round {rnd.get('round')}: examiner reply quote not in the action")
        rnd["examiner_reply"] = replies
        out["prior_rounds"].append(rnd)
    out["not_expressible"] = []
    for n in reading.get("not_expressible", []) or []:
        if n.get("quote") is None or in_action(n.get("quote")):
            out["not_expressible"].append(n)
        else:
            dropped.append(f"not_expressible: quote not in the action: {str(n.get('quote'))[:80]!r}")
    return out, dropped
