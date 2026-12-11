"""Amendment cost and allowable claims taken in full (lane COST, 9 Dec 2026).

Two things computed by code from a response and the record, REPORTED ONLY: they gate nothing, raise no issue, ask
the judge nothing and are not persuasion scores.

1. AMENDMENT COST. For each independent claim the response amends, and each new independent claim: words in the
   claim as examined and as amended, words added and deleted (a word-level diff of the examined text against
   ``Response.claim_text(n)``), the elements added, changed and removed (the library's element ids), and where the
   added text came from, in the classes of the fact card of the examiner-prediction study
   (studies/examiner-prediction/harness/prompts/H3_card.md): none; formal only; a dependent claim taken in full; a
   dependent claim taken in part; the description; or "undetermined" with the reason when the record does not let
   code decide. For a dependent claim taken in: what the action said about it (allowable or rejected; if rejected,
   in which rejections and whether on the same references as the independent claim). Also claims cancelled, claims
   added and dependent claims re-pointed. Per rejection and for the whole response.

2. ALLOWABLE CLAIM TAKEN IN FULL. For each rejected independent claim: whether the response takes in ALL limitations
   of a claim the action indicated allowable (status ``objected-allowable``: objected to as dependent on a rejected
   base claim but allowable if rewritten in independent form) AND of every intervening claim, element by element.

The rules are exact: an element counts as carried when it is the same Element object (an incorporation) or its words
occur, as whole tokens after ``model.normalize``, in the amended claim. Nothing is guessed.
"""
from __future__ import annotations

import difflib
import re

from .model import contains_tokens, normalize
from .response import Amendment  # response imports this module lazily (no cycle)

TITLE = "AMENDMENT (computed by code, not judged; not a forecast)"
WHAT_IT_IS = ("counts from code over the claims as examined and as amended; they do not predict the examiner. In "
              "public data, amended claims were more often rejected again than unamended ones, and a claim that took "
              "in an allowable claim in full was almost always allowed (the examiner prediction study, not yet published; "
              "exploratory findings, not performance figures).")
NONE, FORMAL, DEP_FULL, DEP_PART, DESCRIPTION, UNDETERMINED = (
    "none", "formal only", "dependent claim in full", "dependent claim in part", "description", "undetermined")
FORMAL_GROUNDS = ("112b", "objection")  # an amendment answering only these grounds adds no new limitation
ALLOWABLE_STATUSES = ("objected-allowable", "allowed")
FULL, PART, NOT_TAKEN = "taken in full", "in part", "not taken"
NO_ALLOWABLE_ACTION = "no allowable claim indicated in the action"
NO_ALLOWABLE_CLAIM = "no claim depending from it indicated allowable"

_LABEL = re.compile(r"the limitations of claim \d+: ")
_WORD = re.compile(r"\w+(?:['’-]\w+)*")


def words(text: str) -> list[str]:
    """The words a count compares: lower-cased, typography folded (``model.normalize``), punctuation dropped."""
    return _WORD.findall(normalize(text or ""))


def word_diff(old: str, new: str) -> tuple[int, int]:
    """(words added, words deleted) by a word-level diff (difflib, no junk heuristic: deterministic)."""
    a, b = words(old), words(new)
    added = deleted = 0
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            deleted += i2 - i1
        if op in ("replace", "insert"):
            added += j2 - j1
    return added, deleted


def _amendments_in(arg) -> list:
    """Every Amendment an argument holds in its fields (``amendment``, premises, lists): read by code."""
    out = []
    for v in vars(arg).values():
        for x in (v if isinstance(v, (list, tuple)) else [v]):
            if isinstance(x, Amendment) and x not in out:
                out.append(x)
    return out


class _Cost:
    def __init__(self, resp):
        self.r = resp
        self.m = resp.matter
        self.used_by: dict[int, list] = {}
        for rej, arg in resp.attacks:
            for a in _amendments_in(arg):
                self.used_by.setdefault(id(a), [])
                if rej not in self.used_by[id(a)]:
                    self.used_by[id(a)].append(rej)

    # ---- the action, per claim
    def rejections_of(self, n: int) -> list:
        return [x for x in self.m.rejections if n in x.claims and x.ground != "objection"]

    def references_of(self, n: int) -> list[str]:
        return sorted({ref.id for x in self.rejections_of(n) for ref in x.references})

    def in_action(self, n: int, base: int | None = None) -> dict:
        st = self.m.claim_status(n) if n in self.m.claims else "new"
        out = {"claim": n, "status": st,
               "indicated": ("allowable" if st in ALLOWABLE_STATUSES else "rejected" if st == "rejected" else st)}
        note = getattr(self.m.claims.get(n), "status_note", "") if n in self.m.claims else ""
        if note:
            out["status_note"] = note
        if st == "rejected":
            out["rejections"] = [x.id for x in self.rejections_of(n)]
            out["references"] = self.references_of(n)
            if base is not None:
                out["base_claim"] = base
                out["base_rejections"] = [x.id for x in self.rejections_of(base)]
                out["base_references"] = self.references_of(base)
                out["same_references_as_base"] = out["references"] == out["base_references"]
                out["same_rejections_as_base"] = out["rejections"] == out["base_rejections"]
        return out

    def independent(self, n: int) -> bool:
        c = self.r.all_claims.get(n)
        return c is not None and c.depends_on is None and self.r.redepend.get(n) is None

    def examined_dependents(self) -> list[int]:
        return sorted(n for n, c in self.m.claims.items() if c.depends_on is not None)

    # ---- one piece of added text
    def classify(self, n: int, a: Amendment, text: str) -> dict:
        """Where one amendment's added words came from (one of the card's classes, or undetermined)."""
        family = [d for d in self.examined_dependents() if n in self.m.ancestors(d)]
        others = [d for d in self.examined_dependents() if d not in family]
        if a.incorporate is not None:
            d = a.incorporate
            if d in self.m.claims and self.m.claims[d].depends_on is not None:
                return {"source": DEP_FULL, "from_claim": d, **self._dep(n, d, [e.id for e in self.m.claims[d].elements], [])}
            return {"source": UNDETERMINED, "reason": f"claim {d} is not an examined dependent claim"}
        best = None
        for d in family + others:  # the claim's own dependents first, then the rest, each in number order
            els = self.m.claims[d].elements
            if not els:
                continue
            got = [e for e in els if contains_tokens(e.text, text)]
            if got and (best is None or len(got) / len(els) > best[1]):
                best = (d, len(got) / len(els), got, [e for e in els if e not in got])
            if best and best[1] == 1.0:
                break
        if best is not None:
            d, share, got, miss = best
            return {"source": DEP_FULL if share == 1.0 else DEP_PART, "from_claim": d,
                    **self._dep(n, d, [e.id for e in got], [e.id for e in miss])}
        rejs = self.used_by.get(id(a), [])
        if rejs and all(x.ground in FORMAL_GROUNDS for x in rejs):
            return {"source": FORMAL, "answers": [x.id for x in rejs],
                    "reason": "used only by answers to " + ", ".join(f"{x.id} ({x.ground})" for x in rejs)}
        inside = [d for d in self.m.claims if d != n and contains_tokens(text, self.m.claims[d].text)]
        if inside:
            return {"source": UNDETERMINED,
                    "reason": f"the added words occur inside the text of claim(s) {', '.join(map(str, sorted(inside)))} "
                              "but match none of their elements whole; code does not decide whether that is a "
                              "dependent claim in part"}
        sup = a.support
        if sup is not None:
            ref = sup.ref
            spec = ref is self.m.spec or ref.id == self.m.spec.id or ref.kind == "application"
            if spec:
                return {"source": DESCRIPTION, "support": f"{ref.short} {sup.where}".strip()}
            return {"source": UNDETERMINED, "reason": f"the support pinpoint is in {ref.short}, not the specification"}
        return {"source": UNDETERMINED,
                "reason": "the words are in no examined dependent claim, no answer to a formal ground alone uses the "
                          "amendment, and it gives no support pinpoint"}

    def _dep(self, n: int, d: int, taken: list, missing: list) -> dict:
        return {"elements_taken": taken, "elements_missing": missing, "in_action": self.in_action(d, base=n)}

    # ---- one independent claim
    def claim(self, n: int) -> dict:
        r, m = self.r, self.m
        new = n in r.new_claims
        examined = "" if new else m.claims[n].text
        out = {"claim": n, "new": new, "cancelled": n in r.cancelled,
               "rejections": [x.id for x in self.rejections_of(n)] if not new else []}
        if n in r.cancelled:
            out.update({"amended": False, "words_examined": len(words(examined)), "words_amended": 0,
                        "words_added": 0, "words_deleted": len(words(examined)), "source": "cancelled",
                        "elements": {"added": [], "changed": [], "removed": [e.id for e in m.claims[n].elements]},
                        "added_text": []})
            return out
        amended_text = _LABEL.sub("", r.claim_text(n))
        added, deleted = word_diff(examined, amended_text)
        mine = [a for a in r.amendments if a.claim == n]
        els = {"added": [], "changed": [], "removed": []}
        pieces = []
        if new:
            els["added"] = [e.id for e in r.new_claims[n].elements]
            a = next((a for a in mine if a.add == r.new_claims[n].text), Amendment(n, r.new_claims[n].text))
            pieces.append({"amendment": "new claim", "words": len(words(r.new_claims[n].text)),
                           **self.classify(n, a, r.new_claims[n].text)})
            mine = [x for x in mine if x is not a]
        for a in mine:
            for e in a.removed:
                to = next((x for x in a.new_elements if x.label == e.label + "'"), None)
                if to is not None:
                    els["changed"].append({"from": e.id, "to": to.id})
                else:
                    els["removed"].append(e.id)
            if a.incorporate is not None:
                els["added"] += [e.id for e in a.new_elements]
                pieces.append({"amendment": f"incorporate claim {a.incorporate}",
                               "words": sum(len(words(e.text)) for e in a.new_elements),
                               **self.classify(n, a, "")})
                continue
            if a.add:
                els["added"] += [e.id for e in a.new_elements if e.label.startswith("+")]
            text = a.words
            if text:
                kind = "add" if a.add else "replace" if a.replace else "insert"
                pieces.append({"amendment": kind, "words": len(words(text)), "text": text,
                               **self.classify(n, a, text)})
        out.update({"amended": bool(mine) or new, "words_examined": len(words(examined)),
                    "words_amended": len(words(amended_text)), "words_added": added, "words_deleted": deleted,
                    "elements": els, "added_text": pieces})
        srcs = list(dict.fromkeys(p["source"] for p in pieces))
        out["source"] = (NONE if not pieces else srcs[0] if len(srcs) == 1 else "mixed: " + "; ".join(srcs))
        if new:
            full = [k for k, c in sorted(m.claims.items()) if c.elements
                    and all(contains_tokens(e.text, amended_text) for e in c.elements)]
            out["contains_every_element_of_examined_claims"] = full
        return out

    # ---- item 2
    def allowable(self) -> dict:
        r, m = self.r, self.m
        indicated = sorted(d for d in m.claims if m.claim_status(d) == "objected-allowable"
                           and m.claims[d].depends_on is not None)
        roots = sorted(n for n, c in m.claims.items() if c.depends_on is None and m.claim_status(n) == "rejected")
        per: dict[int, dict] = {}
        for n in roots:
            mine = [d for d in indicated if n in m.ancestors(d)]
            if n in r.cancelled:
                per[n] = {"result": "cancelled", "indicated": mine}
                continue
            if not indicated:
                per[n] = {"result": NO_ALLOWABLE_ACTION, "indicated": []}
                continue
            if not mine:
                per[n] = {"result": NO_ALLOWABLE_CLAIM, "indicated": []}
                continue
            tries = [self._taken(n, d) for d in mine]
            order = {FULL: 0, PART: 1, NOT_TAKEN: 2}
            best = sorted(tries, key=lambda t: (order[t["result"]], -t["share"], t["allowable_claim"]))[0]
            per[n] = {**best, "indicated": mine, "each": tries}
        live = [n for n in roots if n not in r.cancelled]
        every = bool(live) and all(per[n]["result"] == FULL for n in live)
        why = ("no rejected independent claim" if not roots else
               "every rejected independent claim is cancelled" if not live else
               NO_ALLOWABLE_ACTION if not indicated else
               "every rejected independent claim took in an allowable claim in full" if every else
               "not taken in full: " + ", ".join(f"claim {n} ({per[n]['result']})" for n in live
                                                  if per[n]["result"] != FULL))
        return {"indicated_allowable": indicated, "claims": per, "every_rejected_independent_took_allowable_in_full":
                every, "why": why,
                "rule": "taken in full = every element of the allowable claim and of each intervening claim is carried "
                        "by the amended base claim, or by a new independent claim that also carries every element of "
                        "the base claim (same element, or its words as whole tokens after normalization)"}

    def _carried_by(self, c: int) -> tuple[set, str]:
        r = self.r
        ids = {id(e) for e in r.elements(c)}
        text = " ".join(_LABEL.sub("", r.claim_text(x)) for x in [c] + r.ancestors(c))
        return ids, text

    def _taken(self, n: int, d: int) -> dict:
        r, m = self.r, self.m
        chain = list(reversed(m.ancestors(d)))
        between = chain[chain.index(n) + 1:]
        need = [e for x in between + [d] for e in m.claims[x].elements]
        cands = [(n, [])] + [(k, list(m.claims[n].elements)) for k, c in sorted(r.new_claims.items())
                             if self.independent(k)]
        if d not in r.cancelled and self.independent(d):
            cands.append((d, list(m.claims[n].elements)))
        best = None
        for c, extra in cands:
            ids, text = self._carried_by(c)
            req = need + extra
            have = [e for e in req if id(e) in ids or contains_tokens(e.text, text)]
            miss = [e for e in req if e not in have]
            own = [e for e in m.claims[d].elements if e in have]
            res = FULL if not miss else PART if own else NOT_TAKEN
            row = {"result": res, "allowable_claim": d, "intervening": between, "into": c,
                   "share": round(len(have) / len(req), 4) if req else 1.0,
                   "missing": [{"element": e.id, "text": e.text} for e in miss]}
            if best is None or ({FULL: 0, PART: 1, NOT_TAKEN: 2}[res], -row["share"]) < (
                    {FULL: 0, PART: 1, NOT_TAKEN: 2}[best["result"]], -best["share"]):
                best = row
        changed = [e.id for a in r.amendments if a.claim == n for e in a.removed]
        if changed and best["into"] == n:
            best["base_also_changed"] = changed
        return best

    # ---- the whole
    def build(self) -> dict:
        r, m = self.r, self.m
        indep = sorted(n for n, c in m.claims.items() if c.depends_on is None)
        new_indep = sorted(k for k in r.new_claims if self.independent(k))
        claims = {n: self.claim(n) for n in indep + new_indep}
        repointed = [{"claim": c, "from": m.claims[c].depends_on if c in m.claims else None, "to": p}
                     for c, p in sorted(r.redepend.items())
                     if c not in r.cancelled and (c not in m.claims or m.claims[c].depends_on != p)]
        per_rej = {}
        for x in m.rejections:
            mine = [n for n in x.claims if n in claims]
            per_rej[x.id] = {"ground": x.ground, "references": [ref.id for ref in x.references],
                             "independent_claims": mine,
                             "independent_claims_amended": [n for n in mine if claims[n]["amended"]],
                             "words_added": sum(claims[n]["words_added"] for n in mine),
                             "words_deleted": sum(claims[n]["words_deleted"] for n in mine)}
        live = [n for n in claims if not claims[n]["cancelled"]]
        totals = {"independent_claims_examined": len(indep),
                  "independent_claims_amended": sorted(n for n in indep if claims[n]["amended"]),
                  "new_independent_claims": new_indep,
                  "words_added": sum(claims[n]["words_added"] for n in live),
                  "words_deleted": sum(claims[n]["words_deleted"] for n in live),
                  "claims_cancelled": sorted(r.cancelled),
                  "claims_added": sorted(r.new_claims),
                  "dependent_claims_repointed": repointed,
                  "independent_claims_cancelled": sorted(n for n in indep if n in r.cancelled)}
        return {"title": TITLE, "what_it_is": WHAT_IT_IS, "role": "reported only: gates nothing, not a persuasion "
                "score, not a forecast", "claims": claims, "rejections": per_rej, "response": totals,
                "allowable": self.allowable()}


def amendment_cost(resp) -> dict:
    """The structure ``Response.amendment_cost()`` returns (see the module docstring)."""
    return _Cost(resp).build()


def _nums(ns) -> str:
    ns = list(ns)
    return ", ".join(map(str, ns)) if ns else "none"


def _claims(ns, word: str = "claim") -> str:
    """"claim 1", "claims 1, 8, 15" or "no claim"."""
    ns = list(ns)
    return f"no {word}" if not ns else f"{word} {ns[0]}" if len(ns) == 1 else f"{word}s {_nums(ns)}"


def _src(p: dict) -> str:
    s = p["source"]
    if s in (DEP_FULL, DEP_PART):
        ia = p["in_action"]
        if ia["indicated"] == "allowable":
            said = f"indicated allowable ({ia['status']})"
        elif ia["indicated"] == "rejected":
            said = (f"rejected in {_nums(ia.get('rejections', []))}; "
                    + ("same references as claim " if ia.get("same_references_as_base") else "references differ from claim ")
                    + str(ia.get("base_claim")))
        else:
            said = ia["status"]
        part = f", missing {_nums(p['elements_missing'])}" if s == DEP_PART else ""
        return f"claim {p['from_claim']} {'in full' if s == DEP_FULL else 'in part'}{part} ({said})"
    if s == FORMAL:
        return f"formal only ({p['reason']})"
    if s == DESCRIPTION:
        return f"description ({p['support']})"
    if s == UNDETERMINED:
        return f"undetermined ({p['reason']})"
    return s


def amendment_lines(cost: dict | None) -> list[str]:
    """The report section (plain words, short)."""
    if not cost:
        return []
    if cost.get("error"):
        return [f"  {TITLE}: not computed ({cost['error']})"]
    t = cost["response"]
    out = [f"  {TITLE}: {WHAT_IT_IS}"]
    rp = ", ".join(f"{x['claim']} (claim {x['from']} -> {x['to']})" for x in t["dependent_claims_repointed"]) or "none"
    am = t["independent_claims_amended"]
    out.append(f"    whole response: independent claims amended {len(am)} of {t['independent_claims_examined']}"
               + (f" ({_claims(am)})" if am else "") + f"; new independent claims {_nums(t['new_independent_claims'])}; words "
               f"added {t['words_added']}, deleted {t['words_deleted']}; claims cancelled {_nums(t['claims_cancelled'])}; "
               f"added {_nums(t['claims_added'])}; dependent claims re-pointed {rp}")
    for n, c in cost["claims"].items():
        if not c["amended"] and not c["cancelled"]:
            continue
        where = f" ({_nums(c['rejections'])})" if c["rejections"] else " (new)" if c["new"] else ""
        if c["cancelled"]:
            out.append(f"    claim {n}{where}: cancelled ({c['words_examined']} words)")
            continue
        e = c["elements"]
        el = "; ".join(x for x in (
            f"elements added {_nums(e['added'])}" if e["added"] else "",
            "changed " + ", ".join(f"{x['from']} -> {x['to']}" for x in e["changed"]) if e["changed"] else "",
            f"removed {_nums(e['removed'])}" if e["removed"] else "") if x) or "no element added, changed or removed"
        src = "; ".join(dict.fromkeys(_src(p) for p in c["added_text"])) or NONE
        out.append(f"    claim {n}{where}: {c['words_examined']} -> {c['words_amended']} words (+{c['words_added']}, "
                   f"-{c['words_deleted']}); {el}; added text from: {src}")
    unamended = [n for n, c in cost["claims"].items() if not c["amended"] and not c["cancelled"]]
    if unamended:
        out.append(f"    independent claims not amended: {_claims(unamended)}")
    for rid, x in cost["rejections"].items():
        if x["independent_claims"]:
            out.append(f"    {rid}: independent {_claims(x['independent_claims'])}, amended "
                       f"{_nums(x['independent_claims_amended'])}; words +{x['words_added']}, -{x['words_deleted']}")
    al = cost["allowable"]
    parts = []
    if not al["indicated_allowable"]:
        parts.append(NO_ALLOWABLE_ACTION + (f" (rejected independent {_claims(al['claims'])})"
                                            if al["claims"] else ""))
    else:
        parts.append(f"indicated allowable in the action: {_claims(al['indicated_allowable'])}")
    for n, x in (al["claims"].items() if al["indicated_allowable"] else ()):
        res = x["result"]
        if res in (FULL, PART, NOT_TAKEN):
            via = f" (claim {x['allowable_claim']}" + (f" with intervening {_nums(x['intervening'])}"
                                                       if x["intervening"] else "") + f", into claim {x['into']})"
            miss = f", missing {_nums(m['element'] for m in x['missing'])}" if res == PART else ""
            parts.append(f"claim {n} {res}{miss}{via}")
        else:
            parts.append(f"claim {n}: {res}")
    every = al["every_rejected_independent_took_allowable_in_full"]
    out.append("    ALLOWABLE CLAIM TAKEN IN FULL: " + "; ".join(parts)
               + "; every rejected independent claim took in an allowable claim in full: "
               + ("yes" if every else "no" if al["why"] == NO_ALLOWABLE_ACTION else f"no ({al['why']})"))
    return out
