"""Expand a response into prose.

``prose(r)`` renders the compiled document by template: headings, sentences in
order, and a citation after each sentence that is generated from its support
link. No citation is typed by hand, so a printed citation is always the one
that was checked.

A model can write the paragraphs instead: pass ``writer``, a function that
takes a paragraph's plain rendering and returns a rewrite. Code then checks that
every citation and every quotation survived word for word. A rewrite that
drops or alters one is refused and the template text is used.

Styled rendering (lane INFER; operator, 8 Dec 2026: "the rendered response allows us to import any style. The
rendering is done by an LLM with a starting text dictated by code"): ``render(r, writer, style=...)`` or
``r.prose(writer, style=...)``. ``style`` is a short guide or a sample text. Code writes the starting text; the
writer may reword only the advocate's layer (connectives, order within a paragraph, prior-art paraphrase,
emphasis). LOCKED spans are taken from the compiled document (never read out of open prose) and verified by code
after rendering, as exact substrings in their order within the paragraph: quotations with their pinpoints, rule
sentences, claim text, every sentence about our own specification or claims, amendment text, and every Inference
conclusion (the author's counted, guarded sentence). A rewrite that alters or drops one is rejected
(``render-altered-locked``) and the template paragraph is used.
"""
from __future__ import annotations

import inspect
import re
from dataclasses import dataclass, field
from typing import Callable

_TEMPLATES = {
    "col-line": "{cite}, col. {col}, ll. {lines}",
    "paragraph": "{cite} ¶ {para}",
    "page": "{cite} at {page}",
    "section": "{cite} § {section}",
    "pinpoint": "{cite}, {text}",
}


def _citation(link: dict, source: dict, seen: set[str]) -> str | None:
    if source["kind"] == "claims":
        return None  # the sentence itself says which claim it quotes
    first = source["id"] not in seen
    seen.add(source["id"])
    cite = source["citation"] if first else source.get("short", source["citation"])
    if link.get("whole_source"):
        return f"See generally {cite.replace(', {pin}', '').replace(' at {pin}', '')}"
    loc = link["locator"]
    if "{pin}" in cite:
        pin = loc.get("page") or loc.get("text") or loc.get("para") or loc.get("section") or ""
        return cite.replace("{pin}", str(pin))
    return _TEMPLATES[loc["scheme"]].format(cite=cite, **{k: v for k, v in loc.items() if k != "scheme"})


def _quoted(text: str) -> str:
    """A rule quoted exactly, in quotation marks; its own inner quotation marks become single ones."""
    # lane OUTPUT: the replacement is a raw string. It was "‘\1’", in which "\1" is the control character U+0001, so
    # every inner quotation printed as ‘’ with its words gone (MPEP 2181: the term ‘’ or ‘’).
    inner = re.sub(r'"([^"]*)"', r"‘\1’", text.rstrip("."))
    return f"“{inner}.”"


def unquoted(printed: str) -> str:
    """The inverse of ``_quoted``: the words inside the outer quotation marks, inner ‘…’ back to "…"."""
    s = printed.strip()
    if s.startswith("“") and s.endswith("”"):
        s = s[1:-1]
    s = s.rstrip(".")
    return re.sub(r"‘([^‘’]*)’", r'"\1"', s)


def _protected(text: str) -> list[str]:
    """The strings a rewrite must keep exactly: quotations, citations and rule sentences."""
    from .rules import RULES

    quotes = re.findall(r"“[^”]*”", text)
    cites = re.findall(r"\u27e6(.*?)\u27e7", text)
    rules = [_quoted(r.text) if r.form == "quote" else r.text for r in RULES.values()
             if (_quoted(r.text) if r.form == "quote" else r.text) in text]
    # a quoted fact's whole template sentence (lane CONF: "We should always be quoting"): attribution and quotation,
    # kept word for word like a rule sentence. Read from our own template output, never from open prose.
    facts = re.findall(r"(?:^|(?<=[.”⟧] ))[^“”⟦⟧]*? states: “[^”]*”", text)
    return quotes + cites + rules + facts


# Sentence types whose whole text is locked (lane INFER): rule sentences, claim text, amendment text, a claim
# construction (the specification's definition), and the procedural statements of the applicant's own paper.
LOCKED_TYPES = ("rule", "claim_language", "amendment", "claim_construction")
OWN_SOURCE_KINDS = ("application", "specification", "claims", "drawings")


def _locked_spans(s: dict, text: str, sources: dict, conclusions: set) -> list[str]:
    """The spans of one rendered sentence that a writer may not touch, in order: from the compiled sentence (its type,
    its support links' quotations and sources), never from reading the prose."""
    body = text.split(" \u27e6", 1)[0]
    links = s.get("support", [])
    own = any(sources.get(l["source"], {}).get("kind") in OWN_SOURCE_KINDS for l in links)
    if s["type"] in LOCKED_TYPES or own or normalize_ws(s["text"]).rstrip(".") in conclusions:
        spans = [body]
    else:
        spans = []
        for l in links:
            q = l.get("quote")
            pq = _printed_quote(q) if q else ""
            if q and f"“{q}”" in body:
                spans.append(f"“{q}”")
            elif q and pq in body:  # the examiner's words, quoted (lane OUTPUT): inner marks made single
                spans.append(pq)
            elif q and q in body:
                spans.append(q)
    cite = text[len(body):].strip()
    if cite:
        spans.append(cite)  # the pinpoint, word for word, after what it cites
    return spans


def heading_upper(heading: str) -> str:
    """A heading in capitals, a statute's subsection letters kept as the statute writes them (lane PRINTFIX:
    "§ 112(B)", "§ 102(A)(1)")."""
    return re.sub(r"(§\s*\d+[A-Za-z]?)((?:\([A-Za-z0-9]+\))+)", lambda m: m[1] + m[2].lower(), heading.upper())


def normalize_ws(t: str) -> str:
    return " ".join((t or "").split())


SUMMARY_LEAD = re.compile(r"The Office Action, at pages? [\d\s\-–]+, takes the position that ")


def units(doc: dict, conclusions=()) -> list[tuple[str, list[dict]]]:
    """(section heading, paragraphs) in order; each paragraph is {"text", "locked": [spans in order]}. Citations
    are marked \u27e6like this\u27e7. ``conclusions``: the Inference conclusions of the response (locked whole)."""
    sources = {s["id"]: s for s in doc["sources"]}
    conc = {normalize_ws(c).rstrip(".") for c in conclusions}
    seen: set[str] = set()
    out = []
    for section in doc["sections"]:
        paras, cur, locked, prev, sents = [], [], [], None, []
        for s in (x for x in doc["sentences"] if x["section"] == section["id"]):
            if cur and (s["type"] == "rule" or prev == "argument"):
                paras.append({"text": " ".join(cur), "locked": locked, "sentences": sents})
                cur, locked, sents = [], [], []
            links = s.get("support", [])
            quoted = s["type"] == "rule" and links and all(l.get("quote") == s["text"] for l in links)
            # lane PRINTFIX: a sentence that ends in a quotation closed by its own period (“… P(a).”) takes no second one
            text = (_quoted(s["text"]) if quoted else s["text"].rstrip() if re.search(r"[.?!][”’]$", s["text"].rstrip())
                    else s["text"].rstrip(".") + ".")
            # lane OUTPUT: a summary of the action names its page in the sentence itself; no citation follows it
            in_text = s["type"] == "examiner_position" and bool(SUMMARY_LEAD.match(s["text"]))
            cites = [(l["signal"] + " " + c if l.get("signal") and not c.startswith("See") else c)
                     for l, c in ((l, _citation(l, sources[l["source"]], seen)) for l in links
                                  if not (in_text and sources[l["source"]].get("kind") == "office_action")) if c]
            if cites:
                text += " \u27e6" + "; ".join(cites) + "\u27e7"
            cur.append(text)
            sents.append((s, text))  # lane OUTPUT: the compiled sentence and its printed form, for the output pass
            locked += _locked_spans(s, text, sources, conc)
            prev = s["type"]
        if cur:
            paras.append({"text": " ".join(cur), "locked": locked, "sentences": sents})
        out.append((section["heading"], paras))
    return out


def paragraphs(doc: dict) -> list[tuple[str, list[str]]]:
    """(section heading, paragraphs) in order. Citations are marked \u27e6like this\u27e7."""
    return [(h, [p["text"] for p in ps]) for h, ps in units(doc)]


def missing_locked(draft: str, locked: list[str]) -> list[str]:
    """The locked spans a rewrite lost: each must be an exact substring, in order (code; no model)."""
    lost, pos = [], 0
    for span in locked:
        i = draft.find(span, pos)
        if i < 0:
            lost.append(span if draft.find(span) < 0 else span + "  [out of order]")
        else:
            pos = i + len(span)
    return lost


@dataclass
class Rendering:
    """A styled rendering and what code found in it."""
    text: str
    style: str | None
    writer: str
    paragraphs: list = field(default_factory=list)  # {"heading", "template", "written", "accepted", "lost"}
    findings: list = field(default_factory=list)  # "render-altered-locked: ..." per rejected paragraph

    @property
    def rejected(self) -> int:
        return sum(1 for p in self.paragraphs if p["written"] is not None and not p["accepted"])

    def as_dict(self) -> dict:
        return {"style": self.style, "writer": self.writer, "paragraphs": self.paragraphs, "findings": self.findings,
                "rejected": self.rejected, "text": self.text}


def _call_writer(writer, para: str, style, locked):
    try:
        ps = inspect.signature(writer).parameters
    except (TypeError, ValueError):
        ps = {}
    kw = {}
    if "style" in ps:
        kw["style"] = style
    if "locked" in ps:
        kw["locked"] = locked
    return writer(para, **kw)


def render(response, writer: Callable[..., str] | None = None, *, style: str | None = None, level: str = "draft",
           force: bool = False) -> Rendering:
    """The response as text, with a writer and a style. Every locked span is checked after the writer (code). The
    compile refuses a response whose template prose fails the output pass (lane OUTPUT: check() runs it); a written
    paragraph that brings in an output fault of its own is refused like one that alters a locked span."""
    doc = response.compile(level=level, force=force)
    return render_doc(response, doc, writer, style=style)


def render_doc(response, doc: dict, writer: Callable[..., str] | None = None, *, style: str | None = None) -> Rendering:
    """``render`` from a compiled document (no check, no compile: the output pass in ``check`` calls it)."""
    conclusions = [i.conclusion for r, a in list(response.attacks) + [(None, a) for _, a in response.others]
                   for i in response._inferences(r, a)]
    lines = [doc["title"], f"Application No. {doc['metadata']['application']}", ""]
    out = Rendering("", style, getattr(writer, "name", "") if writer else "template")
    # 37 CFR 1.121(c): the complete claim listing, by code; never sent to the writer (lane INFER). Lane FRICTION2: also
    # when nothing is amended, each claim with its status ("Original" unless the record shows an earlier amendment)
    amends = response.amends_claims()
    head = "AMENDMENTS TO THE CLAIMS" if amends else "LISTING OF CLAIMS"
    lines += [head, "",
              ("This listing of claims replaces all prior versions and listings of claims in the application. "
               "Added text is marked <u>underlined</u>; deleted text <s>struck through</s> or in [[double "
               "brackets]].") if amends else
              ("No claim is amended by this reply. This listing of claims replaces all prior versions and listings "
               "of claims in the application (37 CFR 1.121(c))."), ""]
    out.paragraphs.append({"heading": head, "template": lines[-2], "locked": [lines[-2]], "written": None,
                           "accepted": False, "lost": [], "listing": True})
    for row in response.claim_listing():
        line = f"{row['number']}. ({row['status']})" + (f" {row['text']}" if row["text"] else "")
        lines += [line, ""]
        out.paragraphs.append({"heading": head, "template": line, "locked": [line], "row": row,
                               "written": None, "accepted": False, "lost": [], "listing": True})
    lines += ["REMARKS", ""]
    ids = internal_ids(response.matter)
    for heading, paras in units(doc, conclusions):
        lines += [heading_upper(heading), ""]
        for para in paras:
            text, written, lost = para["text"], None, []
            if writer is not None:
                written = _call_writer(writer, para["text"], style, para["locked"])
                lost = missing_locked(written, para["locked"]) + [p for p in _protected(para["text"])
                                                                  if p not in written and p not in para["locked"]]
                if not lost:
                    # lane OUTPUT: the free layer may not bring in an empty slot, an internal label or a bad range
                    had = {c for c, _ in paragraph_flags(para["text"], ids)}
                    new = [(c, m) for c, m in paragraph_flags(written, ids) if c not in had]
                    if new:
                        lost = [f"{c}: {m}" for c, m in new]
                        out.findings.append(f"render-output-fault: {heading}: the rewrite brought in "
                                            + " | ".join(x[:100] for x in lost[:4]))
                    else:
                        text = written
                else:
                    out.findings.append(f"render-altered-locked: {heading}: the rewrite altered or dropped "
                                        f"{len(lost)} locked span(s): " + " | ".join(x[:80] for x in lost[:4]))
            out.paragraphs.append({"heading": heading, "template": para["text"], "locked": para["locked"],
                                   "sentences": para.get("sentences", []), "printed": re.sub(
                                       r"\u27e6(.*?)\u27e7", r"\1.", text),
                                   "written": written, "accepted": writer is not None and not lost, "lost": lost})
            lines += [re.sub(r"\u27e6(.*?)\u27e7", r"\1.", text), ""]
    if out.rejected:
        lines.append(f"[{out.rejected} rewritten paragraph(s) were refused for dropping or changing a citation or "
                     f"quotation; the template text was used.]")
    out.text = "\n".join(lines).rstrip() + "\n"
    return out


def prose(response, writer: Callable[..., str] | None = None, *, level: str = "draft",
          force: bool = False, style: str | None = None) -> str:
    """The response as text. Refuses, like ``compile``, if the response has errors. With ``writer`` (and ``style``),
    each paragraph is rewritten and every locked span checked (see ``render``); the last rendering is kept on the
    response as ``response.last_rendering``."""
    out = render(response, writer, style=style, level=level, force=force)
    response.last_rendering = out
    return out.text


# ---------------------------------------------------------------------------------------------------------------------
# Lane OUTPUT: the output pass. The gate used to check the PROGRAM; these check the PRINTED TEXT, by code only.
#   printed-quotation-altered  a quotation as printed differs from its source (record passage, pinned rule, claim)
#   empty-slot                 a template slot printed empty ("patentable over  for", “”, "( )")
#   internal-label             an id of the matter (rejection, item, finding, element) in printed text
#   bad-page-range             a page or line range printed backwards ("Office Action, 13-11")
#   claim-recites-not-in-claim "Claim N recites “…”" with words not in claim N as amended, or N cancelled (lane RECFIX)
OUTPUT_CODES = ("printed-quotation-altered", "empty-slot", "internal-label", "bad-page-range",
                "claim-recites-not-in-claim")
_RECITES = re.compile(r"\bClaim (\d+)(?:, as amended,)? recites “([^“”]*)”")


def _printed_quote(words: str) -> str:
    """Words as print quotes them (compile.quote_marks): “…”, inner double marks made single."""
    w = (words or "").strip().rstrip(".").strip()
    w = re.sub(r'"([^"]*)"', r"‘\1’", re.sub(r"“([^”]*)”", r"‘\1’", w))
    return f"“{w}”"


def internal_ids(matter) -> list[str]:
    """The ids of the matter that must never be printed: rejections, items, findings, and element ids ("1.f").
    Only ids holding a digit and a letter or separator (a bare claim number is not an id)."""
    ids = []
    for r in matter.rejections:
        ids.append(r.id)
        ids += [it.id for it in r.items]
    ids += [f.id for f in matter.findings]
    for c in matter.claims.values():
        ids += [e.id for e in getattr(c, "elements", [])] if isinstance(getattr(c, "elements", None), list) else \
            [e.id for e in (getattr(c, "elements", None) or {}).values()] if isinstance(getattr(c, "elements", None), dict) else []
    out = [i for i in dict.fromkeys(str(x) for x in ids if x)
           if len(i) >= 2 and re.search(r"\d", i) and not re.fullmatch(r"\d+", i)]
    return sorted(out, key=len, reverse=True)


def _mask(text: str) -> str:
    """The free layer of a printed paragraph: quotations and citations replaced by placeholders."""
    t = re.sub(r"\u27e6.*?\u27e7", "⟦C⟧", text)
    t = re.sub(r"“[^“”]*”", "“Q”", t)
    t = re.sub(r'"[^"\n]*"', '"Q"', t)  # words quoted with straight marks (a claim's own typo, as the action quotes it)
    return t


_EMPTY = [(re.compile(r"\S {2,}\S"), "two spaces where a word was to be printed"),
          (re.compile(r"“\s*”|‘\s*’|\"\s*\"|\(\s*\)|\[\s*\]"), "empty quotation marks or brackets"),
          (re.compile(r"\s[,.;:](?=\s|$)"), "a space before punctuation (a slot printed empty)"),
          (re.compile(r"\b(?:over|of|by|under|from|at|in|to|and|than)\s*[.,;]\s*(?=[A-Z⟦]|$)"),
           "a preposition with nothing after it")]


def _bad_ranges(text: str) -> list[str]:
    """Page and line ranges printed backwards: "13-11", "pages 22-5", "ll. 25-3" (never "4:10-25"). A date is not a
    range (lane LOADFIX: "Office Action mailed 2026-05-12" read as 2026-05): ISO dates, 05-12-2026 and 5/12/2026 are
    blanked first, and a number joined to another by a further hyphen (a chain of three) is never a range."""
    out = []
    text = re.sub(r"(?<!\d)(?:\d{4}[-–/.]\d{1,2}[-–/.]\d{1,2}|\d{1,2}[-–/.]\d{1,2}[-–/.]\d{2,4})(?!\d)", " ", text)
    for m in re.finditer(r"(?<![\d:\[\w.\-–])(\d{1,4})\s*[-–]\s*(\d{1,4})(?![\d\]\w]|[-–]\d)", text):
        a, b = int(m[1]), int(m[2])
        if a > b:
            out.append(m.group(0))
    return out


def paragraph_flags(text: str, ids) -> list[tuple[str, str]]:
    """empty-slot, internal-label and bad-page-range in one printed paragraph (template or written). Code only."""
    flags = []
    free = _mask(text)
    for rx, why in _EMPTY:
        for m in rx.finditer(free):
            flags.append(("empty-slot", f"{why}: …{free[max(0, m.start() - 30):m.end() + 30].strip()}…"))
    for i in ids:
        m = re.search(rf"(?<![\w.\-]){re.escape(i)}(?![\w\-]|\.\w)", free)
        if m:
            flags.append(("internal-label", f"the matter's id {i!r} is printed: …{free[max(0, m.start() - 40):m.end() + 20].strip()}…; "
                                            f"print refers to the action's heading, page and words"))
    cites = " ".join(re.findall(r"\u27e6(.*?)\u27e7", text))
    for r in _bad_ranges(cites) + _bad_ranges(re.sub(r"\u27e6.*?\u27e7", " ", free)):
        flags.append(("bad-page-range", f"the range {r!r} runs backwards"))
    return flags


def _source_texts(response, s: dict, link: dict, sources: dict):
    """Candidate source texts for a quotation printed in sentence ``s`` via ``link``: the passage at the link's
    pinpoint first, then the whole document."""
    m = response.matter
    sid = link.get("source")
    src = sources.get(sid, {})
    kind = src.get("kind")
    if kind == "claims" or s["type"] == "claim_language":
        claims = {**{n: c.text for n, c in m.claims.items()}, **{n: c.text for n, c in response.all_claims.items()}}
        words = " ".join(a.words or "" for a in response.amendments)
        yield from [t for t in claims.values() if t] + ([words] if words.strip() else [])
        # lane LOADFIX item 5: an amended element (a replacement or insertion spliced into the original words) is in
        # neither the original claim nor the bare amendment words; the claim as amended and each amended element are
        for n in dict.fromkeys(a.claim for a in response.amendments):
            try:
                t = response.claim_text(n)
            except Exception:
                t = ""
            if t:
                yield t
        yield from [e.text for a in response.amendments for e in a.new_elements if e.text]
        return
    refs = {r.id: r for r in m.references.values()}
    if getattr(m, "spec", None) is not None:
        refs.setdefault(m.spec.id, m.spec)
    ref = refs.get(sid)
    if ref is None and kind == "office_action":
        ref = next((r for r in m.references.values() if getattr(r, "kind", "") == "office_action"), None)
    if ref is None:
        return
    loc = link.get("locator") or {}
    where = {"paragraph": loc.get("para"), "page": f"p. {loc.get('page')}" if loc.get("page") else None,
             "col-line": f"{loc.get('col')}:{loc.get('lines')}" if loc.get("col") else None,
             "pinpoint": loc.get("text"), "section": loc.get("section")}.get(loc.get("scheme"))
    if where:
        try:
            runs, _, _ = ref.pinpoint_runs(where)
        except Exception:
            runs = []
        for run in runs:
            yield " ".join(t for _, t in run)
    if ref.quoted_text:
        yield ref.quoted_text


def _matches(printed_inner: str, text: str) -> bool:
    from .model import quote_in
    for q in dict.fromkeys([printed_inner, re.sub(r"‘([^‘’]*)’", r'"\1"', printed_inner)]):
        if quote_in(q, text) is not None:
            return True
    return False


def _difference(printed: str, expected: str) -> str:
    import difflib
    sm = difflib.SequenceMatcher(None, expected, printed, autojunk=False)
    out = []
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op != "equal":
            out.append(f"source “{expected[a1:a2]}” printed “{printed[b1:b2]}”".replace("\x01", "\\x01"))
    return "; ".join(out[:3]) or "no difference found in the text (order or position)"


def output_issues(response, doc: dict, rendering: "Rendering") -> list:
    """The output pass over a rendering of ``doc`` (code only; lane OUTPUT). Every locked span is compared to its
    source with the exact matcher (``model.quote_in``, token boundaries, the pincite allowances): a quotation with
    its pinpoint against the record passage (then the document), a rule sentence against the pinned rule and its
    authority extract, claim text against the claims, a claim-listing line against the claim. Then the free layer:
    empty-slot, internal-label, bad-page-range. Returns ``Issue`` errors."""
    from .response import Issue
    from .rules import RULES, fold, pinned
    sources = {x["id"]: x for x in doc["sources"]}
    by_text = {r.text: k for k, r in RULES.items()}
    ids = internal_ids(response.matter)
    issues, seen = [], set()

    def err(code, msg):
        if (code, msg) not in seen:
            seen.add((code, msg))
            issues.append(Issue(code, "error", msg))

    for p in rendering.paragraphs:
        printed = p.get("printed") or p["template"]
        if p.get("listing"):
            row = p.get("row")
            if row and row.get("text") and str(row.get("status", "")).lower() in ("original", "previously presented"):
                claim = response.all_claims.get(row["number"])
                if claim is not None and (claim.text or "").strip() and not _matches(row["text"], claim.text):
                    err("printed-quotation-altered", f"claim listing, claim {row['number']}: "
                                                     + _difference(row["text"], claim.text))
            continue
        for s, text in p.get("sentences", []):
            body = text.split(" \u27e6", 1)[0]
            links = s.get("support", [])
            if s["type"] == "rule" and links and all(l.get("quote") == s["text"] for l in links):
                key = by_text.get(s["text"])
                back = unquoted(body)
                if back != s["text"].rstrip("."):
                    err("printed-quotation-altered", f"rule sentence {key or ''} ({sources.get(links[0]['source'], {}).get('citation', '')}): "
                                                     + _difference(body, _quoted(s["text"])))
                ext = pinned(key) if key else None
                if ext and fold(re.sub(r"\[(\w)\]", r"\1", back)) not in fold(ext["text"]) and fold(
                        re.sub(r"\[(\w)\]", r"\1", s["text"].rstrip("."))) in fold(ext["text"]):
                    err("printed-quotation-altered", f"rule sentence {key}: the printed words are not in the pinned "
                                                     f"extract ({ext.get('source', '')})")
                continue
            for cm in _RECITES.finditer(body):
                # lane RECFIX: "Claim N recites “…”" is true only of claim N as it stands after this response's
                # amendments (a re-pointed dependency, a cancellation); any claim's text is not enough
                n, inner = int(cm.group(1)), cm.group(2).strip()
                if n in response.cancelled:
                    err("claim-recites-not-in-claim", f"“Claim {n} recites …” is printed, but claim {n} is cancelled "
                                                      f"by this response")
                    continue
                own = [response.claim_text(n)] + [e.text for a in response.amendments if a.claim == n
                                                  for e in a.new_elements if e.text]
                if not any(t and _matches(inner, t) for t in own):
                    err("claim-recites-not-in-claim", f"“Claim {n} recites “{inner[:90]}”” is printed, but those words "
                                                      f"are not in claim {n} as it stands after the amendments")
            for qm in re.finditer(r"“([^“”]*)”", body):
                inner = qm.group(1).strip()
                if not inner:
                    err("printed-quotation-altered", f"an empty quotation is printed: …{body[max(0, qm.start() - 60):qm.end()]}")
                    continue
                cands = [l for l in links if l.get("source")]
                ok = False
                for l in cands or [{}]:
                    for t in (_source_texts(response, s, l, sources) if l else []):
                        if _matches(inner, t):
                            ok = True
                            break
                    if ok:
                        break
                if not ok:  # a claim quoted in an examiner-position sentence, or the action's words
                    for t in _source_texts(response, {"type": "claim_language"}, {}, sources):
                        if _matches(inner, t):
                            ok = True
                            break
                if not ok:  # a sentence with no link of its own (a construction): any document of the record
                    docs = list(response.matter.references.values()) + [getattr(response.matter, "spec", None)]
                    ok = any(d is not None and d.quoted_text and _matches(inner, d.quoted_text) for d in docs)
                if not ok:
                    exp = next((l["quote"] for l in links if l.get("quote")), "")
                    err("printed-quotation-altered", f"“{inner[:90]}” as printed matches no source"
                                                     + (f": {_difference(inner, exp)}" if exp else ""))
        for code, msg in paragraph_flags(p["template"] if p.get("written") is None or not p.get("accepted")
                                         else p["written"], ids):
            err(code, f"{p['heading']}: {msg}")
    return issues
