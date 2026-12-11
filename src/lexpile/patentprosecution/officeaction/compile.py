"""Compile a response into an Lexpile v0.3 document (pack us-patent-prosecution).

The output follows SPEC.md v0.3: typed sentences, inferences that name a pack
scheme, one issue per rejection, and a judgment log.
"""
from __future__ import annotations

import re

from . import judge as _judge
from .facts import (AcknowledgeAllowable, Absent, Argument, Asserted, Authority, Depicts, FallsWith, Filed,
                    Mischaracterized, Rebuts, Recites, Teaches)
from .facts import Definition  # lane FIXES
from .facts import Inference  # lane INFER
from .model import Element, ExaminerSays, Rejection, locator, no_pinpoint, normalize
from .rules import PACK, RULES, SCHEMES, SOURCES, pack_grounds, verified
from .response import Report, Response, claims_phrase, ground_phrase, join_names, refs_phrase

# Lexpile has no "found" status: a quote found in the reference but not at a checked
# pinpoint compiles as "unchecked", with a note saying so.
_LINK_STATUS = {"unchecked": "unchecked", "verified": "verified", "found": "unchecked", "hunch": "hunch", "elsewhere": "unchecked",
                "failed": "failed", "rejected": "rejected",
                "undetermined": "unchecked"}  # lane FIG2: a figure reading the panel could not settle

# ---- cures (lane FIXES, lanes/FIXES/OPENLAW-CONFLICT.md; lane PACK: pack 0.3.4 on; 0.3.5 shipped) -----------------
# An objection or a 112(b) point cured by amendment is a result on an issue reached by an act (the amendment), not
# "what a rule means for this claim": its honest type is `conclusion`, as a terminal disclaimer's is in Lexpile's
# own tests. Pack 0.3.4 lets a conclusion rest on an amendment premise, so cures compile as conclusions. The switch
# reads the pack patents has loaded (the shipped copy is byte-identical to the operator's Lexpile pack, tested): an
# older pack loaded with rules.use_pack (one whose conclusion takes no amendment) keeps the type `argument`.
def quote_marks(words: str) -> str:
    """Words printed as a quotation: “…”, the words' own double quotation marks made single (as a rule sentence's
    are, prose._quoted); a closing period is left outside (the sentence's own)."""
    w = (words or "").strip().rstrip(".").strip()
    w = re.sub(r'"([^"]*)"', r"‘\1’", re.sub(r"“([^”]*)”", r"‘\1’", w))
    return f"“{w}”"


# Sentence types that carry substance an answer rests on (lane OUTPUT): what a reply points to beyond the examiner's
# position. A rule alone is not substance (a scheme's default rule is printed for every answer of its kind).
SUBSTANCE_TYPES = ("fact", "claim_language", "absence", "amendment", "procedural", "claim_construction", "argument")

CURE_SCHEMES = ("objection-cured-by-amendment", "indefiniteness-cured-by-amendment")
CURE_AS_CONCLUSION: bool | None = None  # None: decide from the loaded pack; True/False: force


def _loaded_pack() -> dict:
    """The pack patents has loaded now (rules.use_pack rebinds rules.PACK; the PACK imported above is the first)."""
    from . import rules as _rules
    return _rules.PACK


def pack_takes_amendment_conclusion(pack: dict) -> bool:
    """Does this pack let a `conclusion` rest on an `amendment` premise?"""
    found = []

    def walk(reqs):
        for r in reqs or []:
            if "any_of" in r:
                walk(r["any_of"])
            elif "premises" in r:
                found.extend(r["premises"].get("types", []))
    walk(pack.get("types", {}).get("conclusion", {}).get("requires", []))
    return "amendment" in found


def cure_as_conclusion() -> bool:
    """Whether cures compile as conclusions: CURE_AS_CONCLUSION when set; else whether the loaded pack takes an
    amendment as a conclusion's premise (true for packs 0.3.4 on; the shipped default is 0.3.5)."""
    if CURE_AS_CONCLUSION is not None:
        return bool(CURE_AS_CONCLUSION)
    return pack_takes_amendment_conclusion(_loaded_pack())


class _Doc:
    def __init__(self, resp: Response):
        self.resp = resp
        self.m = resp.matter
        self.sources: dict[str, dict] = {}
        self.sections: list[dict] = []
        self.sentences: list[dict] = []
        self.inferences: list[dict] = []
        self.issues: list[dict] = []
        self.memo: dict = {}
        self.arg_sid: dict[int, tuple[str, str | None]] = {}  # id(argument) -> (sentence, inference)
        self.fact_sid: dict[int, str] = {}  # id(fact) -> sentence

    # ---- building blocks ---------------------------------------------------
    def source(self, sid: str, **fields) -> str:
        self.sources.setdefault(sid, {"id": sid, **fields})
        return sid

    def ref_source(self, ref) -> str:
        extra = {"short": ref.short} if ref.short != ref.citation else {}
        return self.source(ref.id, kind=ref.kind, citation=ref.citation, **extra)

    def oa(self, page: str) -> dict:
        self.source("oa", kind="office_action", citation="Office Action", short="Office Action")
        return {"source": "oa", "locator": locator(f"p. {page}" if page.isdigit() else page or "passim"),
                "verification": {"status": "unchecked"}}

    def add(self, type_: str, text: str, section: str, **fields) -> str:
        sid = f"s{len(self.sentences) + 1}"
        self.sentences.append({"id": sid, "type": type_, "section": section, "text": text,
                               **{k: v for k, v in fields.items() if v not in (None, [], {})}})
        return sid

    def once(self, key, make) -> str:
        if key not in self.memo:
            self.memo[key] = make()
        return self.memo[key]

    def infer(self, conclusion: str, premises, scheme: str | None = None, side=()) -> str:
        inf = {"id": f"i{len(self.inferences) + 1}", "conclusion": conclusion,
               "premises": list(dict.fromkeys(premises))}
        side = [s for s in dict.fromkeys(side) if s not in inf["premises"]]
        if side:
            inf["side_premises"] = side
        if scheme:
            inf["scheme"] = scheme
        self.inferences.append(inf)
        return inf["id"]

    # ---- sentences ---------------------------------------------------------
    def rule(self, key: str, section: str) -> str:
        def make():
            # quotation first (ruling 2): an exact sentence carries its words as the link's quote and is printed
            # in quotation marks; a paraphrase is marked as such and cited with "See"
            r = RULES[key]
            rec = verified(key)
            ver = ({"status": "verified", "note": f"checked against {r.authority} by a model, not a person "
                                                  f"({rec.get('date', '')}); text sha256 {rec['text_sha256'][:12]}"}
                   if rec else {"status": "unchecked"})
            support = []
            for sid, loc in r.links:
                self.source(sid, **{k: v for k, v in SOURCES[sid].items() if k != "id"})
                link = {"source": sid, "locator": loc, "verification": dict(ver)}
                if r.form == "quote":
                    link["quote"] = r.text
                else:
                    link["signal"] = "See"
                support.append(link)
            return self.add("rule", r.text, section, support=support)
        return self.once(("rule", key, section), make)  # lane OUTPUT: printed again in a new section

    def claim_language(self, e: Element, section: str, amended: bool = False) -> str:
        def make():
            self.source("claims", kind="claims", citation="claim {pin}")
            # lane RECFIX: a limitation of a claim cancelled into another (amend(1, incorporate=4)) is printed as the
            # limitation of the claim that now carries it; a cancelled claim is never said to recite anything
            host = self.resp.host_claim(e.claim)
            amended_ = amended or host != e.claim
            lead = f"Claim {host}, as amended, recites" if amended_ else f"Claim {host} recites"
            claim = self.resp.all_claims.get(host)
            words = (claim.text if claim else "") + " " + self.resp.claim_text(host) + " " + " ".join(
                a.add or "" for a in self.resp.amendments if a.claim == host)
            ok = normalize(e.text) in normalize(words)
            return self.add("claim_language", f"{lead} “{e.text}”", section, support=[{
                "source": "claims", "locator": {"scheme": "pinpoint", "text": str(host)},
                "quote": e.text, "verification": {"status": "verified" if ok else "unchecked"}}])
        return self.once(("claim", id(e), amended, section), make)

    def rejection_statement(self, rej: Rejection, section: str) -> str:
        def make():
            if rej.art:
                how = "as anticipated by" if rej.ground == "102" else "as unpatentable over"
                text = (f"The Office Action rejects {claims_phrase(rej.claims)} under 35 U.S.C. "
                        f"§ {rej.statute} {how} {refs_phrase(rej)}")
            elif rej.ground == "objection":
                text = (f"The Office Action objects to {claims_phrase(rej.claims)}" if rej.claims else
                        "The Office Action raises an objection")
            elif rej.ground == "odp":
                text = (f"The Office Action rejects {claims_phrase(rej.claims)} on the ground of double patenting"
                        + (f" over {refs_phrase(rej)}" if rej.references else ""))
            elif rej.ground == "other":
                text = f"The Office Action rejects {claims_phrase(rej.claims)}" + (
                    f" under {rej.statute}" if rej.statute and rej.statute != "other" else "")
            else:
                text = f"The Office Action rejects {claims_phrase(rej.claims)} under 35 U.S.C. § {rej.statute}"
            return self.add("examiner_position", text, section, support=[self.oa(rej.oa_page)])
        return self.once(("rej", rej.id), make)

    def mapping_position(self, rej: Rejection, e: Element, section: str, attr: str | None = None) -> str | None:
        # lane PRINTFIX: every reference the examiner pointed to for the element (a pinpoint or a feature), never one
        # the element is merely listed under when another mapping cites something (real_18449618: "asserts that
        # Crouch discloses" for a limitation the action cites only Krishnan for)
        mps = self.resp.positions(rej, e)
        if not mps:
            return None

        def clause(mp, first: bool) -> str:
            what = f"“{e.text}”" if first else "it"
            # never an empty pinpoint, nor the reader's placeholder for none ("at not specified", lane SAYFIX)
            at = f" at {mp.where.strip()}" if not no_pinpoint(mp.where) else ""
            feats = [f.feature for f in mp.features if (f.feature or "").strip()] or (
                [mp.feature] if (mp.feature or "").strip() else [])
            # the examiner's feature is the action's words: quoted as such, never pasted into the sentence (lane
            # PRINTFIX: "SARDA's The SYNC output from ... corresponds to"); words not verbatim in the action are left out
            shown = [quote_marks(f) for f in feats if self.resp.in_action_text(f)]
            return f"{mp.reference.short} discloses {what}{at}" + (f", pointing to {join_names(shown)}" if shown else "")

        def make():
            parts = [clause(mp, i == 0) for i, mp in enumerate(mps)]
            text = "The Office Action asserts that " + (
                parts[0] if len(parts) == 1 else
                ", ".join(f"that {p}" if i else p for i, p in enumerate(parts[:-1])) + f", and that {parts[-1]}")
            links = list({(mp.oa_page or rej.oa_page): self.oa(mp.oa_page or rej.oa_page) for mp in mps}.values())
            return self.add("examiner_position", text, section, support=links,
                            attrs={"mapping": attr} if attr else None)
        sid = self.once(("map", tuple(id(mp) for mp in mps)), make)
        if attr:  # the sentence may have been made earlier, by an argument that set no attribute
            next(s for s in self.sentences if s["id"] == sid)["attrs"] = {"mapping": attr}
        return sid

    def rationale_position(self, rej: Rejection, section: str, rat=None) -> str:
        rat = rat or rej.the_rationale
        if rat is None:
            return self.rejection_statement(rej, section)
        return self.once(("rat", id(rat)), lambda: self.add(
            "examiner_position", f"The Office Action asserts that {rat.text}", section,
            support=[self.oa(rat.oa_page or rej.oa_page)]))

    def examiner(self, words: str, summary: str, page: str, section: str) -> str:
        """The examiner's position in print (lane OUTPUT). When code finds ``words`` verbatim on a page of the action,
        they are quoted, cited to that page: "The Office Action states: “…”". Otherwise the sentence is introduced as
        a summary, never with "states:" and never in quotation marks: "The Office Action, at page N, takes the
        position that …" (the page is in the sentence, so no citation follows it)."""
        resp = self.resp
        at = resp.action_page_of(words, page) if words else None
        # lane PRINTFIX: an action text with no page numbers (USPTO XML flattened) still holds the examiner's words;
        # they are quoted from it, cited to the action as a whole, instead of being forced into "takes the position
        # that <words>" ("takes the position that provide a corresponding output ...")
        whole = (not at and words and not resp.action_has_pages() and resp.in_action_text(words))
        if at or whole:
            key = ("exq", normalize(words), section)  # the same words quoted twice in one section print once
            if key in self.memo:
                return self.memo[key]
            link = {**self.oa(at or ""), "quote": words.strip()}
            self.memo[key] = self.add("examiner_position", f"The Office Action states: {quote_marks(words)}",
                                      section, support=[link])
            return self.memo[key]
        s = (summary or words or "").strip().rstrip(".")
        # lane PRINTFIX: a reader's paraphrase ("the examiner says the searching ...", "the examiner rejects claims 1
        # and 7 as ...") is not printed as what the action "takes the position" the examiner says
        # a verb of saying is dropped ("the examiner says X" -> "takes the position that X"); a verb whose object is not
        # a clause ("finds it unclear", "considers X to be") keeps its sentence with the action as subject
        lead_verb = re.match(r"(?i)the examiner\s+(says|states|asserts|contends|notes|argues|explains|concludes|"
                             r"maintains)\s+that\s+|the examiner\s+(says|states|asserts|contends)\s+", s)
        act = re.match(r"(?i)the examiner\s+(rejects|objects|requires|interprets|treats|reads|maps|relies|finds|"
                       r"considers|notes|explains|concludes|maintains|argues)\b", s)
        if lead_verb:
            act = None
        pp = resp.page_phrase(page)
        if act:
            text = "The Office Action " + s[len("the examiner"):].strip()  # the page follows as its citation
            return self.add("examiner_position", text, section, support=[self.oa(page)])
        if lead_verb:
            s = s[lead_verb.end():]
        s = s[:1].lower() + s[1:] if s[:1].isupper() and not s[:2].isupper() else s
        lead = f"The Office Action, at {pp}, takes the position that " if pp else "The Office Action takes the position that "
        return self.add("examiner_position", lead + s, section, support=[self.oa(page)])

    def item_position(self, rej: Rejection, item, section: str) -> str:
        if item is None:
            return self.rejection_statement(rej, section)
        return self.once(("item", id(item)), lambda: self.examiner(
            getattr(item, "examiner_words", "") or "", item.text, item.oa_page or rej.oa_page, section))

    def fact(self, f, section: str, rej: Rejection | None = None) -> str:
        def make():
            if isinstance(f, Inference):
                # lane INFER: the author's own sentence. No pack scheme names a free inference, so it compiles as an
                # argument sentence declared needs_support (attorney argument: Lexpile's open gap, by design) with an
                # inference from its premises (and its backing) and no scheme
                prem = [self.fact(p, section, rej) for p in f.premises]
                if f.backing is not None:
                    prem.append(self.fact(f.backing, section, rej))
                sid = self.add("argument", f.conclusion, section, declaration="needs_support")
                if prem:
                    self.infer(sid, prem)
                return sid
            if isinstance(f, Filed):
                return self.add("procedural", f.text, section)
            if isinstance(f, Authority):
                src = self.source("auth-" + re.sub(r"[^A-Za-z0-9]+", "-", f.cite).strip("-").lower(),
                                  kind="mpep" if f.cite.upper().startswith("MPEP") else "case", citation=f.cite)
                link = {"source": src, "locator": {"scheme": "section", "section": f.section or f.cite},
                        "verification": {"status": "verified" if f.status == "found" else
                                         "failed" if f.status == "not-found" else "unchecked",
                                         **({"note": f"found in {f.found_in}"} if f.found_in else {})}}
                if f.quote:
                    link["quote"] = f.quote
                else:
                    link["signal"] = "See"
                return self.add("rule", f.proposition, section, support=[link])
            if isinstance(f, ExaminerSays):  # lane OUTPUT: quoted when verbatim in the action, else a summary
                return self.examiner(f.text, f.text, f.oa_page or (rej.oa_page if rej else ""), section)
            if isinstance(f, Asserted):
                return self.add("fact", f.text, section, declaration="needs_support")
            if isinstance(f, Recites):
                return self.claim_language(f.element, section)
            if isinstance(f, Rebuts):
                return self.add("fact", f.text, section, declaration="needs_support") if not f.facts else \
                    self.once(("reply", id(f.reply)), lambda: self.add(
                        "examiner_position", f"In reply to the earlier argument, the Office Action asserts that "
                                             f"{f.reply.text.rstrip('.')}", section, support=[self.oa(f.reply.oa_page)]))
            self.ref_source(f.ref)
            ver = {"status": _LINK_STATUS[f.status]}
            if f.reason:
                ver["note"] = f.reason
            if isinstance(f, Teaches) and f.cite.status == "found" and f.status in ("found", "unchecked"):
                ver["note"] = f.cite.note
            if isinstance(f, Teaches) and f.cite.against:
                ver["note"] = (ver.get("note", "") + f"; quote checked against {f.cite.against}").lstrip("; ")
            if isinstance(f, Depicts) and f.text_first:  # lane FIG2: the figure pointed to, and the passage quoted
                return self.add("fact", f.text, section, support=[
                    {"source": f.ref.id, "locator": locator(f.figure),
                     "verification": {"status": "verified" if f.lookup else _LINK_STATUS[f.status],
                                      "note": f"numeral(s) {', '.join(f.numerals)} looked up in the sheet inventory "
                                              f"({'both reads' if f.lookup else f.reason})"}},
                    {**f.quote.link(), "verification": {"status": _LINK_STATUS.get(f.quote.status, "unchecked")}}])
            if isinstance(f, Depicts):
                return self.add("fact", f.text, section, support=[{
                    "source": f.ref.id, "locator": locator(f.figure), "verification": ver}])
            if isinstance(f, Absent):
                search = {"method": f.method}
                if f.terms:
                    search["terms"] = list(f.terms)
                # lane PRINTFIX: the action is not a prior-art reference: "Action does not disclose any part of
                # Crouch ... designated" becomes "The Office Action does not identify ..." (the judge's statement,
                # f.text, is unchanged)
                text = (f"The Office Action does not identify {f.what}" if getattr(f.ref, "kind", "") == "office_action"
                        else f.text)
                return self.add("absence", text, section, support=[{
                    "source": f.ref.id, "whole_source": True, "search": search, "verification": ver}])
            if isinstance(f, Definition):  # the premise reports the quotation; the construction sentence is f.text
                return self.add("fact", f"The specification states: “{f.cite.quote}”", section,
                                support=[{**f.cite.link(), "verification": ver}])
            return self.add("fact", f.text, section, support=[{**f.cite.link(), "verification": ver}])
        sid = self.once(("fact", id(f), section), make)  # lane OUTPUT: each section quotes what it rests on
        self.fact_sid.setdefault(id(f), sid)
        return sid

    def amendment(self, a, section: str) -> str:
        def make():
            if a.incorporate is not None:
                text = (f"Claim {a.claim} is amended to incorporate the limitations of claim {a.incorporate}, "
                        f"and claim {a.incorporate} is cancelled")
            elif a.claim in self.resp.new_claims:
                text = f"New claim {a.claim} is presented"
            elif a.add:
                text = f"Claim {a.claim} is amended to recite “{a.add}”"
            elif a.replace:
                text = f"Claim {a.claim} is amended to replace “{a.replace[0]}” with “{a.replace[1]}”"
            elif a.insert:
                text = f"Claim {a.claim} is amended to insert “{a.insert[0]}” after “{a.insert[1]}”"
            else:
                text = f"Claim {a.claim} is amended to delete “{a.delete}”"
            support = []
            if a.support is not None:
                self.ref_source(a.support.ref)
                support = [{**a.support.link(), "verification": {"status": _LINK_STATUS[a.support.status]}}]
            return self.add("amendment", text, section, support=support,
                            declaration=None if support else "needs_support")
        return self.once(("amend", id(a)), make)

    # ---- one argument ------------------------------------------------------
    def premise(self, rej: Rejection | None, arg: Argument, p, section: str) -> str:
        """The sentence for one planned premise (see Response.plan)."""
        resp = self.resp
        if p.tag == "rule":
            return self.rule(p.obj, section)
        if p.tag == "claim":
            e, amended = p.obj
            return self.claim_language(e, section, amended)
        if p.tag == "mapping":
            attr = "mischaracterized" if isinstance(arg, Mischaracterized) else None
            return self.mapping_position(rej, p.obj, section, attr)
        if p.tag == "rationale":
            return self.rationale_position(rej, section, p.obj)
        if p.tag == "item":
            return self.item_position(rej, p.obj, section)
        if p.tag == "finding":
            f = p.obj
            return self.once(("finding", f.id), lambda: self.examiner(f.text, f.text, f.oa_page, section))
        if p.tag == "final":
            return self.once(("final",), lambda: self.add(
                "examiner_position", "The Office Action is made final", section, support=[self.oa("")]))
        if p.tag == "ack":
            ack = p.obj
            # lane SAYFIX: cited at the page the words are on, when code finds them on one (as `examiner` does)
            return self.once(("ack", id(ack)), lambda: self.add(
                "examiner_position", f"The Office Action acknowledges that {ack.text}", section,
                support=[self.oa(resp.action_page_of(ack.text, ack.oa_page) or ack.oa_page
                                 or (rej.oa_page if rej else ""))]))
        if p.tag == "amendment":
            return self.amendment(p.obj, "amendments" if self.has_section("amendments") else section)
        if p.tag == "change":
            a = p.obj
            support = []
            if a.support is not None:
                self.ref_source(a.support.ref)
                support = [{**a.support.link(), "verification": {"status": _LINK_STATUS[a.support.status]}}]
            return self.add("amendment", resp.argument_text(rej, a, printed=True), "amendments" if self.has_section("amendments")
                            else section, support=support, declaration=None if support else "needs_support")
        if p.tag == "procedural":
            return self.add("procedural", p.obj, section)
        return self.fact(p.obj, section, rej)

    def has_section(self, sid: str) -> bool:
        return any(s_["id"] == sid for s_ in self.sections)

    def point_back(self, sids, before: int, section: str) -> str | None:
        """Lane OUTPUT: when every premise of substance an answer rests on was printed earlier in this section (shared
        with an earlier answer), print one sentence pointing to them, so the answer's paragraph says what it rests
        on and is not a bare traversal in print. Names the claims and places, never characterizes them."""
        idx = {s["id"]: i for i, s in enumerate(self.sentences)}
        # an amendment is printed under its own heading and the answer that rests on it names it ("answered by the
        # amendment of claim 1"); it is not pointed back to (lane PRINTFIX: that gave "relies on Spec. [00126], quoted
        # above", the amendment's support passage, which was cited there, never quoted)
        sub = [self.sentences[idx[s]] for s in dict.fromkeys(sids) if s in idx
               and self.sentences[idx[s]]["type"] in SUBSTANCE_TYPES and self.sentences[idx[s]]["type"] != "amendment"]
        if not sub:
            return None
        # lane PRINTFIX: also when only SOME premises were printed earlier in the section (a fact two arguments share
        # prints once, under the first): the later answer cites them, so it does not read as resting on less
        partial = any(idx[s["id"]] >= before for s in sub)
        sub = [s for s in sub if idx[s["id"]] < before]
        if not sub:
            return None
        claims = sorted({int(l["locator"]["text"]) for s in sub if s["type"] == "claim_language"
                         for l in s.get("support", []) if str(l.get("locator", {}).get("text", "")).isdigit()})
        quoted, cited = [], []  # lane PRINTFIX: "quoted above" only for a quotation in fact printed above
        for s in sub:
            if s["type"] == "claim_language":
                continue
            for l in s.get("support", []):
                src = self.sources.get(l.get("source"), {})
                if not src or src.get("kind") == "office_action":
                    continue
                cite = src.get("short", src.get("citation", ""))
                loc = l.get("locator") or {}
                pin = str(loc.get("para") or loc.get("page") or loc.get("text") or loc.get("section") or "")
                if l.get("whole_source"):
                    place = cite.replace(", {pin}", "").replace(" at {pin}", "")
                elif "{pin}" in cite:
                    place = cite.replace("{pin}", pin)
                elif loc.get("scheme") == "col-line":
                    place = f"{cite}, col. {loc.get('col')}, ll. {loc.get('lines')}"
                else:
                    place = f"{cite} {pin}".strip()
                q = (l.get("quote") or "").strip()
                printed = bool(q) and (f"“{q}”" in s["text"] or quote_marks(q) in s["text"])
                (quoted if printed else cited).append(place)
        quoted = list(dict.fromkeys(quoted))
        cited = [c for c in dict.fromkeys(cited) if c not in quoted]
        q_what = ([f"the language of {claims_phrase(claims)}"] if claims else []) + quoted
        if not q_what and not cited:
            return None
        also = "also " if partial else ""
        if q_what and cited:
            text = (f"As to this position, Applicant {also}relies on {join_names(q_what)}, quoted above, and on "
                    f"{join_names(cited)}, cited above")
        elif q_what:
            text = f"As to this position, Applicant {also}relies on {join_names(q_what)}, quoted above"
        else:
            text = f"As to this position, Applicant {also}relies on {join_names(cited)}, cited above"
        return self.add("procedural", text, section)

    def cure_text(self, rej: Rejection, arg: Argument) -> str:
        """The result a cure states, by template: "<the item> is answered by <the act>" (no reason, no rule)."""
        from .facts import AmendSpecification, CorrectedDrawings
        item = self.resp._item(rej, arg) if arg.target == "item" else None
        about = self.resp.printed_about(rej, item)  # lane OUTPUT: the action's terms, no item id
        a = getattr(arg, "amendment", None)
        # lane PRINTFIX: every amendment the cure is given is named (a combined Argue(..., item, a1, a1b, a7) printed
        # only "the amendment of claim 1")
        amends = [x for x in getattr(arg, "premises", []) if type(x).__name__ == "Amendment"] or (
            [a] if a is not None else [])
        cl = sorted({x.claim for x in amends})
        by = ("the replacement drawing sheets" if isinstance(arg, CorrectedDrawings) else
              "the amendment of the specification" if isinstance(arg, AmendSpecification) else
              f"the amendment of claim {cl[0]}" if len(amends) == 1 else
              f"the amendments of {claims_phrase(cl)}" if amends else "the amendment")
        return f"{about[0].upper()}{about[1:]} is answered by {by}"

    def argument(self, rej: Rejection | None, arg: Argument, section: str, holder: str | None = None) -> str:
        resp = self.resp
        text = resp.argument_text(rej, arg, holder, printed=True)  # lane OUTPUT: the action's terms, no ids
        if isinstance(arg, FallsWith) and rej is not None:
            # lane OUTPUT: every derivative item of a rejection in one sentence, in the action's own terms
            key = ("falls", rej.id)
            if key in self.memo:
                self.arg_sid[id(arg)] = self.memo[key]
                return self.memo[key][0]
            falls = [a for r, a in resp.attacks if r is rej and isinstance(a, FallsWith)]
            withs = {w for a in falls for w in a.with_}
            heads = [self.arg_sid[id(a)][0] for r, a in resp.attacks
                     if r is rej and a.target == "item" and id(a) in self.arg_sid and not isinstance(a, FallsWith)
                     and getattr(resp._item(r, a), "id", None) in withs]
            parts = []
            for a in falls:
                it = resp._item(rej, a)
                pp = resp.page_phrase(resp.item_page(rej, it)) if it is not None else ""
                parts.append((f"{claims_phrase(it.claims)}" + (f" ({pp})" if pp else "")) if it is not None and it.claims
                             else (f"at {pp}" if pp else "stated above"))
            parts = list(dict.fromkeys(parts))
            text = (f"The {'position' if len(parts) == 1 else 'positions'} the Office Action takes as to "
                    f"{join_names(parts)} {'rests' if len(parts) == 1 else 'rest'} on the positions answered above "
                    f"and {'falls' if len(parts) == 1 else 'fall'} with them")
            if heads:
                sid = self.add("conclusion", text, section)
                iid = self.infer(sid, list(dict.fromkeys(heads)))
            else:
                sid, iid = self.add("argument", text, section, declaration="needs_support"), None
            self.memo[key] = (sid, iid)
            self.arg_sid[id(arg)] = (sid, iid)
            return sid
        if isinstance(arg, AcknowledgeAllowable) and rej is not None:
            # not an argument: a procedural statement, and the conclusion it supports
            proc = self.add("procedural", text, section)
            sid = self.add("conclusion", f"The objection to {claims_phrase((resp._item(rej, arg) or rej).claims)} "
                                         f"falls away once the claims it depends from are allowed", section)
            iid = self.infer(sid, [proc])
            self.arg_sid[id(arg)] = (sid, iid)
            return sid
        if arg.scheme not in SCHEMES or SCHEMES[arg.scheme].get("pack") is None:
            # not a pack scheme (acknowledged-allowable, falls-with): a declared gap, with no inference
            sid = self.add("argument", text, section, declaration="needs_support",
                           challenges=[self.item_position(rej, resp._item(rej, arg), section)] if rej else None)
            self.arg_sid[id(arg)] = (sid, None)
            return sid
        ctype, prem, side = resp.plan(rej, arg, holder)
        if arg.scheme in CURE_SCHEMES and rej is not None and cure_as_conclusion():
            ctype, text = "conclusion", self.cure_text(rej, arg)  # a result reached by an act (OPENLAW-CONFLICT.md)
        if arg.scheme == "objection-defect-not-in-record" and rej is not None:  # pack 0.3.5 (lane OBJ): the record
            ctype = "conclusion"  # shows the result (a fact and the examiner's position); no rule is applied
        if arg.scheme == "held-in-abeyance" and rej is not None:  # the pack's scheme (from 0.3.4): what the rule allows
            item = resp._item(rej, arg) if arg.target == "item" else None
            text = (f"Under 37 CFR 1.111(b), " + (resp.printed_about(rej, item) if item else
                                                  f"the {ground_phrase(rej)} objection")
                    + f" may be held in abeyance until {arg.until}")
        challenges: list[str] = []
        if rej is not None and arg.target == "element" and resp.mapping(rej, arg.element) is not None:
            attr = "mischaracterized" if isinstance(arg, Mischaracterized) else None
            challenges.append(self.mapping_position(rej, arg.element, section, attr))
        before = len(self.sentences)
        premises = [self.premise(rej, arg, p, section) for p in prem]
        sides = [self.premise(rej, arg, p, section) for p in side]
        for p, sid in zip(prem + side, premises + sides):
            if p.tag in ("rationale", "item", "finding", "final") and sid not in challenges:
                challenges.append(sid)
        self.point_back(premises + sides, before, section)
        miss = resp._missing(arg) if type(arg).__name__ == "NoRationale" else ""
        if miss and any(s["text"].strip().rstrip(".") == miss.strip().rstrip(".") for s in self.sentences
                        if s["section"] == section):
            # lane PRINTFIX: the reason is the author's Inference, already printed as this answer's premise; it is not
            # printed a second time after a colon (18449618, 18695072: the paragraph printed twice)
            text = "For the reasons stated above, the Office Action does not articulate a reasoned basis for the proposed combination"
        sid = self.add(ctype, text, section, challenges=challenges)
        iid = self.infer(sid, premises, arg.scheme, sides)
        self.arg_sid[id(arg)] = (sid, iid)
        return sid

def compile_response(resp: Response, report: Report | None = None) -> dict:
    report = report or resp.check()
    d = _Doc(resp)
    m = resp.matter
    conclusions: list[tuple[Rejection, str, list[int]]] = []
    last_by_rej: dict = {}  # rejection id -> (its last conclusion sentence, claims won)

    if resp.amendments:
        d.sections.append({"id": "amendments", "heading": "Amendments to the Claims"})
        for a in resp.amendments:
            d.amendment(a, "amendments")

    for rej in m.rejections:
        section = rej.id
        if rej.art or rej.ground in ("112a", "112b", "101"):
            heading = f"Rejection of {claims_phrase(rej.claims).capitalize()} under 35 U.S.C. § {rej.statute}"
        elif rej.ground == "odp":
            heading = f"Rejection of {claims_phrase(rej.claims).capitalize()} for Double Patenting"
        elif rej.ground == "objection":
            heading = (f"Objection to {claims_phrase(rej.claims).capitalize()}" if rej.claims else
                       "Objection" + (f" ({rej.statute})" if rej.statute and rej.statute != "objection" else ""))
        else:
            heading = f"Rejection of {claims_phrase(rej.claims).capitalize()}"
        d.sections.append({"id": section, "heading": heading})
        stated = d.rejection_statement(rej, section)
        refs = refs_phrase(rej)
        grounds, _ = pack_grounds(rej.ground, rej.basis)
        issue = {"id": rej.id, "raised_by": [stated],
                         "title": f"{claims_phrase(rej.claims).capitalize()}, {ground_phrase(rej)}"
                                  + (f" over {refs}" if refs else "")}
        named = [g for g in grounds if g != "any"]
        if len(named) == 1:
            issue["ground"] = named[0]
        elif named:
            issue["note"] = "ground: one of " + ", ".join(named) + " (the basis is not recorded)"
        d.issues.append(issue)

        args = [d.argument(rej, arg, section) for r, arg in resp.attacks if r is rej]
        mine = [s for s in report.standing if s.rejection == rej.id]
        won = [s.claim for s in mine if s.overcome]
        if not args and won:
            # lane INFER (drafter friction 5): claims that ride on an argument made against the base claim in a
            # rejection this one leans on ("depend from claim 1 and are patentable for at least the same reasons")
            leaned = [r for r in rej.leans_on if r.id in last_by_rej]
            if leaned:
                via = leaned[0]
                bases = sorted({a for c in won for a in resp.ancestors(c) if a in last_by_rej[via.id][1]})
                dep_lang = []
                for c in won:
                    opening = resp.claim_text(c).split(",")[0].strip()  # lane RECFIX: the claim as amended (its new parent)
                    dep_lang.append(d.once(("dep", c), lambda c=c, opening=opening: d.add(
                        "claim_language", f"Claim {c} recites “{opening}”", section, support=[{
                            "source": d.source("claims", kind="claims", citation="claim {pin}"),
                            "locator": {"scheme": "pinpoint", "text": str(c)}, "quote": opening,
                            "verification": {"status": "verified" if normalize(opening) in normalize(
                                resp.claim_text(c)) else "unchecked"}}])))
                all_won = all(s.overcome for s in mine)
                last = d.add("conclusion",
                             f"{claims_phrase(won).capitalize()} {'depends' if len(won) == 1 else 'depend'} from "
                             f"{claims_phrase(bases) if bases else 'the claims addressed above'} and "
                             + (f"{'is' if len(won) == 1 else 'are'} patentable over {refs_phrase(rej)} for at least the "
                                f"same reasons" if refs_phrase(rej) else
                                f"the {ground_phrase(rej)} rejection of {claims_phrase(won)} is answered for at least "
                                f"the same reasons")
                             + f", because the rejection relies on the finding answered above for "
                             f"{claims_phrase(bases) if bases else 'those claims'} and cites nothing further for it",
                             section, resolves=[rej.id] if all_won else None)
                d.infer(last, [last_by_rej[via.id][0]] + dep_lang, "allowable-by-dependency")
                conclusions.append((rej, last, won))
                last_by_rej[rej.id] = (last, won)
            continue
        if not args or not won:
            continue
        all_won = all(s.overcome for s in mine)
        # lane PRINTFIX: in a non-art rejection a claim with its own item answered here, or its own amendment given to
        # an answer here, is answered in its own right, not "for at least the same reasons" as its parent
        # (real_18646573: claim 7, its own §112(b) point and its own amendment, printed as riding on claim 1)
        own: set[int] = set()
        if not rej.art:
            for r_, a_ in resp.attacks:
                if r_ is not rej or a_.target != "item":
                    continue
                it = resp._item(rej, a_)
                own |= set(getattr(it, "claims", None) or [])
                if a_.scheme == "terminal-disclaimer-filed":
                    # lane SAYFIX: a terminal disclaimer obviates the rejection for every claim it names alike; no
                    # claim "depends from the claims addressed above and is patentable over" the reference
                    own |= set((getattr(it, "claims", None) or rej.claims) or [])
                own |= {x.claim for x in getattr(a_, "premises", []) if type(x).__name__ == "Amendment"}
                if getattr(a_, "amendment", None) is not None:
                    own.add(a_.amendment.claim)
        roots = [c for c in won if c in own or not any(a in won for a in resp.ancestors(c))]
        deps = [c for c in won if c not in roots]
        tail = (f"{refs_phrase(rej)} therefore does not anticipate {claims_phrase(roots)}" if rej.ground == "102"
                else f"{claims_phrase(roots).capitalize()} therefore would not have been obvious over {refs_phrase(rej)}"
                if rej.ground == "103" else
                f"The {ground_phrase(rej)} {'objection' if rej.ground == 'objection' else 'rejection'} of "
                f"{claims_phrase(roots)} is therefore answered")
        head = d.add("conclusion", tail, section, resolves=[rej.id] if all_won and not deps else None)
        d.infer(head, args)
        last = head
        if deps:
            base = f"claim {roots[0]}" if len(roots) == 1 else "the claims addressed above"
            verb = "depends" if len(deps) == 1 else "depend"
            verb2 = "is" if len(deps) == 1 else "are"
            dep_lang = []
            for c in deps:
                opening = resp.claim_text(c).split(",")[0].strip()  # lane RECFIX: the claim as amended (its new parent)
                dep_lang.append(d.once(("dep", c), lambda c=c, opening=opening: d.add(
                    "claim_language", f"Claim {c} recites “{opening}”", section, support=[{
                        "source": d.source("claims", kind="claims", citation="claim {pin}"),
                        "locator": {"scheme": "pinpoint", "text": str(c)}, "quote": opening,
                        "verification": {"status": "verified" if normalize(opening) in normalize(
                            resp.claim_text(c)) else "unchecked"}}])))
            last = d.add("conclusion",
                         f"{claims_phrase(deps).capitalize()} {verb} from {base} and {verb2} patentable over "
                         f"{refs_phrase(rej)} for at least the same reasons" if refs_phrase(rej) else
                         # lane OUTPUT: no reference to name (101, 112): never "patentable over  for"
                         f"{claims_phrase(deps).capitalize()} {verb} from {base}, and the {ground_phrase(rej)} "
                         f"rejection of {claims_phrase(deps)} is answered for at least the same reasons", section,
                         resolves=[rej.id] if all_won else None)
            d.infer(last, [head] + args + dep_lang, "allowable-by-dependency")
        conclusions.append((rej, last, won))
        last_by_rej[rej.id] = (last, won)

    if resp.others:
        d.sections.append({"id": "other", "heading": "Other Matters"})
        good = {id(a) for h, a in resp.others if not any(i.rejection in (f"finding {h}", "finality")
                                                          and i.severity == "error" for i in report.issues)}
        for holder, arg in resp.others:
            sid = d.argument(None, arg, "other", holder)
            if holder == "final" and id(arg) in good:
                head = d.add("conclusion", "The finality of the Office Action should be withdrawn", "other")
                d.infer(head, [sid])
                req = d.add("request", "Applicant requests that the finality of the Office Action be withdrawn", "other")
                d.infer(req, [head])

    if conclusions:
        d.sections.append({"id": "closing", "heading": "Conclusion"})
        for rej, concl, won in conclusions:
            what = (f"the rejection of {claims_phrase(won)} under 35 U.S.C. § {rej.statute}"
                    if rej.art or rej.ground in ("112a", "112b", "101") else
                    f"the {ground_phrase(rej)} {'objection to' if rej.ground == 'objection' else 'rejection of'} "
                    f"{claims_phrase(won)}")
            req = d.add("request", f"Applicant requests withdrawal of {what}", "closing")
            d.infer(req, [concl])

    judgments, unplaced = _judgments(d, resp)

    doc = {
        "lexpile": "0.3",
        "id": re.sub(r"[^A-Za-z0-9_.-]+", "-", f"{m.application}-{resp.name}").strip("-"),
        "title": "Response to Office Action",
        "pack": "us-patent-prosecution@0.3",
        "metadata": {"application": m.application, "strategy": resp.name, "generator": f"lexpile {_version()}",
                     "compiled_with_errors": not report.ok,
                     "confidence": _confidence_note(report),
                     "pack_file": {k: _loaded_pack()[k] for k in ("id", "version", "sha256")},
                     **({"judgments_not_placed": unplaced} if unplaced else {})},
        "sections": d.sections,
        "sources": list(d.sources.values()),
        "sentences": d.sentences,
        "inferences": d.inferences,
        "issues": d.issues,
    }
    if judgments:
        doc["judgments"] = judgments
    return doc


def _confidence_note(report) -> dict:
    """The two confidence figures for the document's metadata (lane CONF): never one number."""
    c = report.confidence or {}
    whole = c.get("response") or {}
    keep = ("judgments", "measured", "assumed", "all_correct", "floor")
    i, p = whole.get("integrity") or {}, whole.get("persuasion") or {}
    ikeep = keep + ("expected_undetected_defects", "prior_bad", "prior_bad_status", "measured_status",
                    "allowance_classes", "catch_all_if_all_bad")
    sc = getattr(report, "scores", {}) or {}
    g = c.get("gate") or {}
    est = g.get("estimate") or {}

    def fig(x):
        return {k: (x or {}).get(k) for k in ("all_correct", "floor", "judgments", "measured", "assumed")}
    # lane GATE (ruling 9 Dec 2026): the integrity estimate per rejection, other matters and whole paper, with what
    # its threshold is for, so the document cannot be read as gated by it when it was not
    estimate = {"role": g.get("estimate_role"), "ruling": g.get("ruling"), "threshold": g.get("threshold"),
                "threshold_for": est.get("threshold_for"), "whole": fig(est.get("whole")),
                "rejections": {rid: fig(x) for rid, x in (est.get("rejections") or {}).items()},
                "other": fig(est.get("other")),
                "advisories": [{k: a.get(k) for k in ("code", "bucket", "all_correct", "threshold")}
                               for a in g.get("advisories") or []]} if g else None
    # lane COST: amendment cost and allowable claims taken in full, by code; reported only (not a forecast)
    return {"note": c.get("note", ""), "gate": c.get("gate"), "integrity_estimate": estimate,
            "amendment": c.get("amendment"),
            "scores": {k: ({"score": v.get("score"), "status": v.get("status", "estimate"), "label": v.get("label")}
                           if isinstance(v, dict) else v) for k, v in sc.items()},
            "integrity": {**{k: i.get(k) for k in ikeep}, "exact_checks": c.get("exact_checks"),
                          "extraction": c.get("extraction"), "errors": (c.get("errors") or {}).get("integrity", 0)},
            "composition": (c.get("composition") or {}).get("response"),  # lane INFER
            "persuasion_by_rejection": {k: v for k, v in (c.get("persuasion_by_rejection") or {}).items()
                                        if k in ("label", "counts", "weakest")},
            "persuasion": {**{k: p.get(k) for k in keep}, "label": p.get("label"), "prior": p.get("base_rate"),
                           "combined": None, "truth_label": "the examiner's next action",
                           "errors": (c.get("errors") or {}).get("persuasion", 0)}}


def _version() -> str:
    from . import __version__
    return __version__


def _judgments(d: _Doc, resp: Response) -> tuple[list[dict], list[dict]]:
    """The judgment log, each entry pointed at what it judged (SPEC 8).

    A fact's own judgment (supports, absent, figure) and an absence-hit go on the fact's
    support link; a described judgment on the amendment's support link; everything an
    argument asked (sufficient, claimed, relevant, matches, combination, guard, ...) on
    its inference (or, for a declared gap, its sentence). What has no place in the
    document (a finding left with a note) is listed in metadata, not dropped silently.
    """
    target: dict[str, dict] = {}

    def put(key, t):
        if key and key not in target:
            target[key] = t

    facts = {}
    for _, a in list(resp.attacks) + list(resp.others):
        for f in a.all_facts():
            facts[id(f)] = f
    for fid, sid in d.fact_sid.items():
        f = facts.get(fid)
        s = next((x for x in d.sentences if x["id"] == sid), None)
        if s is None or not s.get("support"):
            continue
        if f is not None:
            put(getattr(f, "judgment", None), {"kind": "support", "id": sid, "index": 0})
        for k in getattr(resp, "_fact_keys", {}).get(fid, []):
            put(k, {"kind": "support", "id": sid, "index": 0})
    for a in resp.amendments:
        sid = d.memo.get(("amend", id(a)))
        for k in getattr(resp, "_amend_keys", {}).get(id(a), []):
            put(k, {"kind": "support", "id": sid, "index": 0} if sid else None)
    for _, a in list(resp.attacks) + list(resp.others):
        where = d.arg_sid.get(id(a))
        if where is None:
            continue
        sid, iid = where
        t = {"kind": "inference", "id": iid} if iid else {"kind": "sentence", "id": sid}
        for k in getattr(resp, "_attack_keys", {}).get(id(a), []) + getattr(resp, "_other_keys", {}).get(id(a), []):
            put(k, t)
    mine = set(getattr(resp, "_used", [])) | {getattr(f, "judgment", None) for f in facts.values()} | set(target)
    out, unplaced = [], []
    for j in {j["key"]: j for j in _judge.config.log if j["key"] in mine}.values():
        entry = {"by": {"kind": "model", "name": j["by"] or "judge"},
                 "answer": ("supported" if j["ok"] else "not supported") + (f": {j['reason']}" if j["reason"] else ""),
                 "shown": j["shown"], "flag": not j["ok"], "prompt_version": _judge.PROMPT_VERSION}
        t = target.get(j["key"])
        if t is None:
            unplaced.append({"key": j["key"], "kind": j["kind"], "label": j["label"], **entry})
        else:
            out.append({"target": t, **entry})
    return out, unplaced
