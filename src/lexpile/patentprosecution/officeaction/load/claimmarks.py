"""Claim text as examined, without the words an earlier amendment struck (lane CLAIMS).

The event folders hold the claims the action examined as USPTO text (``02a_claims_as_examined.txt``): the claims
document's ST.96 XML with every tag dropped. An amendment's listing marks deleted words ``<com:Del>`` and inserted
words ``<com:Ins>``; dropping the tags leaves BOTH in the text with nothing to tell them apart ("the welding data relates
to is representative of an input voltage"). This module puts the struck words back out, by code, in this order:

(a) **marked source.** The same claims document's xmlarchive (kept in the case folder as ``claims_examined.st96.xml``,
    taken from the cache of the paced USPTO path that built the event) is read with its Del/Ins markings: deleted runs
    dropped, inserted runs kept. A claim is taken from it only when the marked text read the old way (markings
    ignored) is the listing's own claim, word for word (alphanumeric identity), so the XML is proved to be the
    document the listing came from.
(b) **reconstruction.** With no marked source: the claim before the amendment (an earlier claims document) and the
    amendment's text layer are aligned word by word; a run of old words standing next to an insertion is a candidate
    for "old text the amendment replaced". A candidate is accepted only when exactly one choice makes the claim's text
    at every seam match the action's own quotation of it (the action quotes the claims it rejects); otherwise the
    claim is left and flagged.
(c) **broken words.** "relati ve", "landmar k": two fragments are joined only when the joined word is found elsewhere
    in the claim set or the specification and neither fragment is itself such a word.

``suspects`` is the detector: a claim that still holds suspected struck words (a sentence going on in lower case
after a period, word fragments, words the action's quotation of the claim does not have between two quoted runs) is
flagged. Nothing here reads what the words mean.
"""
from __future__ import annotations

import difflib
import html
import re

MARKED_FILE = "claims_examined.st96.xml"
MARKED_META = "claims_examined.st96.json"

_TAG = re.compile(r"<[^>]+>")
_INLINE = {"del", "ins", "claimreference", "ocrconfidencedata", "b", "i", "u", "sup", "sub", "smallcaps",
           "claimlabeltext", "o"}
IMAGE = "[inline image]"


# ------------------------------------------------------------------ (a) the ST.96 claims document with its markings
def _unent(s: str) -> str:
    return html.unescape(s)


def st96_runs(xml: str) -> list[dict]:
    """The claims document's text as runs {"t", "st" ('' | 'del' | 'ins'), "low" (inside an OCR-confidence wrapper),
    "soft" (an inline tag boundary: no text)}. The document metadata (code, application number, date) is left out;
    an inline image becomes "[inline image]"; a block tag is a space."""
    runs: list[dict] = []
    stack: list[str] = []
    low = meta = 0
    img: list[str] | None = None
    pos = 0

    def add(t, **kw):
        st = "del" if "del" in stack else ("ins" if "ins" in stack else "")
        runs.append(dict({"t": t, "st": st, "low": bool(low)}, **kw))

    for m in _TAG.finditer(xml):
        if m.start() > pos:
            txt = _unent(xml[pos:m.start()])
            if img is not None:
                img.append(txt)
            elif not meta:
                add(txt)
        pos = m.end()
        raw = m.group(0)
        if raw.startswith(("<?", "<!")):
            if img is None:
                add(" ")
            continue
        nm = re.match(r"<(/?)\s*([^\s/>]+)", raw)
        close, name = (nm.group(1) == "/"), (nm.group(2).split(":")[-1].lower() if nm else "")
        selfclose = raw.endswith("/>")
        if img is not None:
            if close and name == "image":
                add(IMAGE)
                img = None
            continue
        if name == "image" and not close and not selfclose:
            img = []
            continue
        if name == "documentmetadata" and not selfclose:
            meta = max(0, meta + (-1 if close else 1))
            add(" ")
            continue
        if name in ("del", "ins"):
            if not selfclose:
                add("", soft=True)
                if close:
                    if name in stack:
                        del stack[len(stack) - 1 - stack[::-1].index(name)]
                else:
                    stack.append(name)
            continue
        if name == "ocrconfidencedata":
            if not selfclose:
                add("", soft=True)
                low = max(0, low + (-1 if close else 1))
            continue
        if name in _INLINE and not selfclose:
            add("", soft=True)
            continue
        add(" ")
    if pos < len(xml) and not meta:
        add(_unent(xml[pos:]))
    return runs


def _settle(runs: list[dict]) -> list[dict]:
    """An inline tag boundary joins with no space ("weldin<Ins>g" is one word) except where two blocks were welded:
    after . , ; : ) before a letter, and an all-caps word before a capitalised one."""
    runs = [dict(r) for r in runs]
    for k, r in enumerate(runs):
        if not r.get("soft"):
            continue
        prev = "".join(x["t"] for x in runs[max(0, k - 6):k])[-2:]
        nxt = "".join(x["t"] for x in runs[k + 1:k + 7])[:2]
        if not prev or not nxt or prev[-1].isspace() or nxt[0].isspace():
            continue
        p1, n1, n2 = prev[-1], nxt[0], (nxt[1] if len(nxt) > 1 else "")
        weld = p1.isupper() and len(prev) > 1 and prev[-2].isupper() and n1.isupper() and n2.islower()
        if (p1 in ".,;:)" and n1.isalpha()) or weld:
            r["t"] = " "
    return runs


def st96_marked(xml: str) -> tuple[str, int]:
    """The claims document as one marked text: ``<s>`` around deleted runs, ``<u>`` around inserted runs, whitespace
    collapsed. Returns (text, number of marked runs inside an OCR low-confidence wrapper)."""
    runs = _settle(st96_runs(xml))
    out, i, low = [], 0, 0
    while i < len(runs):
        r = runs[i]
        if not r["st"]:
            out.append(r["t"])
            i += 1
            continue
        j, buf = i, []
        while j < len(runs) and runs[j]["st"] == r["st"]:
            buf.append(runs[j]["t"])
            low += 1 if runs[j]["low"] and runs[j]["t"].strip() else 0
            j += 1
        s = "".join(buf)
        core = s.strip()
        if core:
            tag = "s" if r["st"] == "del" else "u"
            out.append(f"{s[:len(s) - len(s.lstrip())]}<{tag}>{core}</{tag}>{s[len(s.rstrip()):]}")
        else:
            out.append(s)
        i = j
    text = re.sub(r"\s+", " ", "".join(out)).strip()
    # adjacent runs of one kind are one run ("<s>relati</s><s>ve</s>" is the struck word "relative": no space is added
    # where the XML had none)
    text = re.sub(r"</s>(\s*)<s>", r"\1", text)
    text = re.sub(r"</u>(\s*)<u>", r"\1", text)
    return text, low


def is_st96_claims(xml: str) -> bool:
    return bool(re.search(r"<uspat:Claim\b", xml or ""))


def new_view(marked: str) -> str:
    """The text as amended: struck runs dropped, inserted runs kept."""
    t = re.sub(r"\s*<s>.*?</s>\s*(?=[.,;:])", "", marked, flags=re.S)  # no space left before a stop
    t = re.sub(r"<s>.*?</s>", " ", t, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"</?u>", "", t)).strip()


def old_view(marked: str) -> str:
    """The text as the tag-stripped listing holds it: both struck and inserted runs, markings dropped."""
    return re.sub(r"\s+", " ", re.sub(r"</?[su]>", " ", marked)).strip()


def _mask(marked: str) -> str:
    """Same length as ``marked``; struck runs and the u-tags blanked, so a claim number inside a struck run is not a
    claim marker."""
    t = re.sub(r"<s>.*?</s>", lambda m: " " * len(m[0]), marked, flags=re.S)
    return re.sub(r"</?u>", lambda m: " " * len(m[0]), t)


def marked_segments(marked: str, markers) -> dict[int, str]:
    """{claim number: its marked text}, claims found in order the way ``split_listing`` finds them (``markers`` is
    event._markers)."""
    masked = _mask(marked)
    starts = markers(masked, True)
    single = markers(masked, False)
    if len(starts) < 0.8 * len(single):
        starts = single
    out = {}
    for i, (num, _, s) in enumerate(starts):
        e = starts[i + 1][1] if i + 1 < len(starts) else len(marked)
        seg = marked[s:e]
        if i + 1 < len(starts):
            seg = re.sub(rf"\s{num + 1}\s*$", " ", seg)
        out[num] = seg
    return out


def _alnum(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def struck_runs(seg: str) -> list[str]:
    return [re.sub(r"\s+", " ", m[1]).strip() for m in re.finditer(r"<s>(.*?)</s>", seg, re.S)]


def inserted_runs(seg: str) -> list[str]:
    return [re.sub(r"\s+", " ", m[1]).strip() for m in re.finditer(r"<u>(.*?)</u>", seg, re.S)]


# ------------------------------------------------------------------ word alignment and projection
def tokens(t: str) -> list[str]:
    return (t or "").split()


def _key(tok: str) -> str:
    return _alnum(tok) or tok


def project(old: str, new: str, piece: str) -> str | None:
    """``piece`` (a slice of ``old``, e.g. an element the reading cut) carried over to ``new``: the words of ``new``
    aligned to it (struck words gone, words inserted inside it kept). None when nothing of it is left or it is not in
    ``old``."""
    ot, nt = tokens(old), tokens(new)
    ok, nk = [_key(t) for t in ot], [_key(t) for t in nt]
    pk = "".join(_alnum(t) for t in tokens(piece))
    if not pk:
        return None
    acc, starts = "", []
    for t in ot:
        starts.append(len(acc))
        acc += _alnum(t)
    at = acc.find(pk)
    if at < 0:
        return None
    end = at + len(pk)
    i = max(k for k, s in enumerate(starts) if s <= at)
    j = max(k for k, s in enumerate(starts) if s < end) + 1
    while j < len(ot) and not _alnum(ot[j]) and tokens(piece) and not _alnum(tokens(piece)[-1]):
        j += 1  # a trailing punctuation token of the piece
    keep: list[int] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ok, nk, autojunk=False).get_opcodes():
        if op == "equal":
            for d in range(i2 - i1):
                if i <= i1 + d < j:
                    keep.append(j1 + d)
        elif op in ("insert", "replace") and i1 > i and i2 < j:
            keep += list(range(j1, j2))  # words put in strictly inside the piece
        elif op == "replace" and i <= i1 and i2 <= j and j2 > j1:
            keep += list(range(j1, j2))
    if not keep:
        return None
    out = " ".join(nt[min(keep):max(keep) + 1])
    return out if _alnum(out) and _alnum(out) in _alnum(new) else None


# ------------------------------------------------------------------ the action's quotations of a claim
def action_words(action: str) -> str:
    """The action as one string of lower-case letters and digits (spacing, punctuation, entities and tokenisation
    aside: "weldin g -type" and "welding-type" are the same)."""
    return _alnum(html.unescape(action or ""))


def _runs(ck: list[str], ak: list[str], n: int = 5) -> list[tuple[int, int, int]]:
    """Maximal common word runs (claim index, action index, length), at least ``n`` words."""
    index: dict[tuple, list[int]] = {}
    for p in range(len(ak) - n + 1):
        index.setdefault(tuple(ak[p:p + n]), []).append(p)
    out, seen = [], set()
    for i in range(len(ck) - n + 1):
        for p in index.get(tuple(ck[i:i + n]), []):
            if (i - 1, p - 1) in seen or (i > 0 and p > 0 and ck[i - 1] == ak[p - 1]):
                seen.add((i, p))
                continue
            k = n
            while i + k < len(ck) and p + k < len(ak) and ck[i + k] == ak[p + k]:
                k += 1
            out.append((i, p, k))
            seen.add((i, p))
    return out


def _words(t: str) -> tuple[list[str], list[str]]:
    toks = [x for x in re.findall(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?", html.unescape(t or ""))]
    return toks, [x.lower().replace("’", "'") for x in toks]


def quotation_gaps(claim: str, action: str, n: int = 5, max_gap: int = 40) -> dict:
    """Where the action quotes this claim: words of the claim that sit between two runs the action quotes back to
    back (``claim_extra``: suspected struck words, or words the examiner left out), and words the action has between
    two runs that follow each other in the claim (``action_extra``). Also the share of claim words inside a quoted
    run of ``n`` or more words (``covered``)."""
    ct, ck = _words(claim)
    _, ak = _words(action)
    runs = _runs(ck, ak, n)
    covered = set()
    for i, _, k in runs:
        covered.update(range(i, i + k))
    claim_extra, action_extra, spans = set(), set(), set()
    for i1, p1, k1 in runs:
        e1, f1 = i1 + k1, p1 + k1  # where the first run ends, in the claim and in the action
        for i2, p2, k2 in runs:
            # the second run may share its first words with the end of the first ("location" in "radar's location |
            # by determining" and "reference location, | by determining"): it is trimmed to start where the first
            # run ends on the side where they touch
            o = f1 - p2  # back to back in the action (overlap o >= 0)
            if 0 <= o < k2 and i2 + o > e1 and i2 + o - e1 <= max_gap:
                claim_extra.add(" ".join(ct[e1:i2 + o]))
                spans.add((e1, i2 + o))
            o = e1 - i2  # back to back in the claim
            if 0 <= o < k2 and p2 + o > f1 and p2 + o - f1 <= max_gap:
                action_extra.add(" ".join(ak[f1:p2 + o]))
    return {"claim_extra": sorted(claim_extra), "action_extra": sorted(action_extra), "spans": sorted(spans),
            "covered": round(len(covered) / len(ck), 3) if ck else 0.0}


def inserted_words(claim: str, previous: str) -> tuple[set[int], set[int]]:
    """Word positions of ``claim`` (as ``_words`` counts them) inserted relative to ``previous``, and those aligned
    equal to it."""
    ck, pk = _words(claim)[1], _words(previous)[1]
    ins, eq = set(), set()
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, pk, ck, autojunk=False).get_opcodes():
        (eq if op == "equal" else ins).update(range(j1, j2))
    return ins, eq


# ------------------------------------------------------------------ (c) broken words and the detector
_WORD = re.compile(r"[A-Za-z]+(?:-[A-Za-z]+)*")
_SHORT_WORDS = {"a", "an", "as", "at", "be", "by", "do", "if", "in", "is", "it", "no", "of", "on", "or", "so", "to", "up",
                "we", "and", "are", "for", "the"}


class Vocabulary:
    """The words of the specification and the claim set, with where they stand: a fragment ("landmar" in "landmar k")
    is not made a word by its own occurrences next to its other half."""

    def __init__(self, spec: str, claims: list[str]):
        self.spec = {w.lower() for w in _WORD.findall(spec or "")}
        self.count: dict[str, int] = {}
        self.pairs: dict[tuple[str, str], int] = {}
        for t in claims:
            ws = [w.lower() for w in _WORD.findall(t or "")]
            for k, w in enumerate(ws):
                self.count[w] = self.count.get(w, 0) + 1
                if k + 1 < len(ws):
                    self.pairs[(w, ws[k + 1])] = self.pairs.get((w, ws[k + 1]), 0) + 1

    def __contains__(self, w: str) -> bool:
        w = w.lower()
        return w in self.spec or w in self.count

    def is_word(self, w: str, beside: str = "", before: bool = True) -> bool:
        """``w`` is a word of its own: in the specification, or in the claims somewhere other than next to ``beside``
        (the other fragment). A one- or two-letter string counts only if it is a common word (a symbol "k" or a unit
        "g" does not make the fragment "k" a word)."""
        w, o = w.lower().lstrip("-"), beside.lower().lstrip("-")
        if w in _SHORT_WORDS:
            return True
        if len(w) < 3:
            return False
        if w in self.spec:
            return True
        pair = self.pairs.get((w, o) if before else (o, w), 0)
        return self.count.get(w, 0) > pair


def vocabulary(spec: str, claims) -> Vocabulary:
    return Vocabulary(spec, list(claims))


def _fragment_pairs(text: str, vocab: Vocabulary):
    toks = tokens(text)
    for k in range(len(toks) - 1):
        a = re.sub(r"^[^A-Za-z]+", "", toks[k])
        b = re.sub(r"[^A-Za-z-]+$", "", toks[k + 1])
        if not (re.fullmatch(r"[A-Za-z]+", a) and re.fullmatch(r"-?[A-Za-z]+(?:-[A-Za-z]+)*", b)):
            continue
        if re.search(r"[^A-Za-z]$", toks[k]):
            continue  # "torch," then a word: punctuation ends the first token
        joined = (a + b).lower()
        if joined in vocab and not vocab.is_word(a, b, True) and not vocab.is_word(b, a, False):
            yield k, a, b, a + b


def repair_fragments(text: str, vocab: set[str]) -> tuple[str, list[str]]:
    """(c): join "landmar k" into "landmark" where the joined word is elsewhere in the claim set or specification and
    neither fragment is such a word. Returns (text, log)."""
    toks, log = tokens(text), []
    pairs = list(_fragment_pairs(text, vocab))
    for k, a, b, w in reversed(pairs):
        toks[k:k + 2] = [toks[k].replace(a, w, 1) + toks[k + 1][len(b):]]
        log.append(f"broken word joined: '{a} {b}' -> '{w}' (the joined word is in the claim set or specification; "
                   f"neither fragment is)")
    return " ".join(toks), list(reversed(log))


_ABBREV = r"(?:e\.g|i\.e|etc|approx|vs|no|nos|fig|figs|eq|wt|ca|cf|al|ex)"


def suspects(text: str, action: str, vocab: Vocabulary, *, amended: bool = False, previous: str | None = None,
             text_layer: bool = False, quoted: dict | None = None) -> list[str]:
    """Signs, by code, that a claim still holds words an amendment struck. Each sign is one line.

    (1) the claim goes on in lower case after a sentence-ending period; (2) word fragments ("relati ve"); and, for a
    claim the listing marks amended only (an original claim cannot hold struck words, so there a gap is the examiner
    leaving words out): (3) words between two runs the action quotes back to back, when they are old words (in the
    claim before the amendment) standing next to inserted words, or when no earlier version is on hand; (4) with
    ``text_layer`` (the claim read from text that cannot show strike-through, no marked source), an amended claim
    that differs from the claim before only by insertions: whatever the amendment struck would still be in it."""
    out = []
    for m in re.finditer(r"(?<=[a-z0-9)\]])\.\s+(?=[a-z]{2,})", text):
        before = re.search(r"(\w+)$", text[:m.start()])
        if before and re.fullmatch(_ABBREV, before[1], re.I) or re.search(r"\b[a-z]\.[a-z]$", text[:m.start()], re.I):
            continue
        out.append(f"the text goes on in lower case after a period: …{text[max(0, m.start() - 40):m.end() + 60]}…")
    for _, a, b, w in _fragment_pairs(text, vocab):
        out.append(f"word fragments '{a} {b}' (the word '{w}' is elsewhere in the claims or specification)")
    if not amended:
        return out
    q = quoted if quoted is not None else quotation_gaps(text, action)
    ct = _words(text)[0]
    ins, eq = inserted_words(text, previous) if previous else (set(), set())
    for a, b in q["spans"]:
        w = " ".join(ct[a:b])
        if previous and not (all(x in eq for x in range(a, b)) and ((a - 1) in ins or b in ins)):
            continue
        out.append(f"the action quotes the claim without the words “{w}” (between two runs it quotes back to back)"
                   + ("; they are words of the claim before the amendment, next to inserted words" if previous else ""))
    if text_layer and (ins or not previous):
        # the text layer keeps struck words, so a deletion never shows: an amended claim with words added (or with no
        # earlier version to compare) is unconfirmed whatever else the comparison shows (the earlier version may hold
        # struck words of its own: real_18746849 claim 18 "som ething o f")
        out.append("amended, but read from text that cannot show strike-through and no marked copy is on hand: any "
                   "words the amendment struck would still be in it"
                   + ("" if previous else " (no earlier version of the claim on hand to compare)"))
    return list(dict.fromkeys(out))


# ------------------------------------------------------------------ (b) reconstruction from the claim before
def reconstruct(current: str, previous: str, action: str, *, window: int = 24, max_run: int = 40) \
        -> tuple[str | None, list[str], list[str]]:
    """(b): ``current`` is the amendment's text layer (old and new words in sequence), ``previous`` the claim before
    the amendment. For each run the alignment shows as inserted, the candidates are: nothing struck, or a run of
    old words directly before or after it (1 to ``max_run`` words). A candidate is supported when the result's text at
    both seams (``window`` letters and digits each side) is found in the action. The reconstruction is accepted only
    when every insertion has exactly one supported candidate; the result must then also differ from ``previous`` by
    replacements and insertions only. Returns (text or None, notes, struck runs)."""
    pt, ct = tokens(previous), tokens(current)
    pk, ck = [_key(t) for t in pt], [_key(t) for t in ct]
    aw = action_words(action)
    ops = difflib.SequenceMatcher(None, pk, ck, autojunk=False).get_opcodes()
    inserts = [(j1, j2) for op, i1, i2, j1, j2 in ops if op == "insert"]
    if not inserts:
        return None, ["no inserted run: nothing to reconstruct"], []
    equal = set()
    for op, i1, i2, j1, j2 in ops:
        if op == "equal":
            equal.update(range(j1, j2))
    drop: set[int] = set()
    notes = []

    def seam_ok(keep: list[int], cut: int) -> bool:
        left = "".join(_alnum(ct[x]) for x in keep if x < cut)[-window:]
        right = "".join(_alnum(ct[x]) for x in keep if x >= cut)[:window]
        # both sides must carry real context: a seam with one letter on a side ("A" + "hinge...") proves nothing
        return (left + right) in aw if min(len(left), len(right)) >= min(12, window) else False

    for j1, j2 in inserts:
        cands = [("none", set())]
        for k in range(1, max_run + 1):
            if j1 - k >= 0 and all(x in equal for x in range(j1 - k, j1)):
                cands.append((f"{k} words before", set(range(j1 - k, j1))))
            if j2 + k <= len(ct) and all(x in equal for x in range(j2, j2 + k)):
                cands.append((f"{k} words after", set(range(j2, j2 + k))))
        good = []
        for name, cut in cands:
            keep = [x for x in range(len(ct)) if x not in cut and x not in drop]
            seams = []
            if cut:
                lo, hi = min(cut), max(cut) + 1
                seams.append(lo if lo < j1 else j2)  # X meets the words around the struck run
                seams.append(hi if hi > j2 else j1)
            else:
                seams += [j1, j2]
            ok = all(seam_ok(keep, s) for s in seams if 0 < s < len(ct))
            if ok:
                good.append((name, cut))
        x = " ".join(ct[j1:j2])
        if len(good) != 1:
            notes.append(f"insertion “{x[:60]}”: {len(good)} candidates match the action's quotation "
                         f"({', '.join(g[0] for g in good) or 'none'}); not reconstructed")
            return None, notes, []
        name, cut = good[0]
        drop |= cut
        notes.append(f"insertion “{x[:60]}”: struck run = {name}"
                     + (f" (“{' '.join(ct[y] for y in sorted(cut))[:80]}”)" if cut else "") + ", the only candidate "
                     "whose seams the action quotes")
    if not drop:
        return None, notes + ["every insertion is new text with nothing struck (the action quotes it so)"], []
    result = " ".join(ct[x] for x in range(len(ct)) if x not in drop)
    # a clean set of replacements by construction: every dropped run is old words (aligned "equal" to the claim
    # before) standing directly next to an inserted run, so the result differs from the claim before only by
    # replacing those runs with the inserted words
    struck, run = [], []
    for x in range(len(ct) + 1):
        if x in drop:
            run.append(ct[x])
        elif run:
            struck.append(" ".join(run))
            run = []
    return result, notes, struck


# ------------------------------------------------------------------ the marked source, from the paced path's cache
ODP_DOCUMENTS = "https://api.uspto.gov/api/v1/patent/applications/{app}/documents"


def _cached(cache_dir, url: str) -> bytes | None:
    """A response the USPTO path (oa-3 loader/netgate, the paced door the event folders were built through) cached:
    ``<cache>/<h[:2]>/<h>`` with h = sha256 of the URL. Read only; no request is made here."""
    import hashlib
    from pathlib import Path
    h = hashlib.sha256(url.encode("utf-8")).hexdigest()
    f = Path(cache_dir) / h[:2] / h
    return f.read_bytes() if f.is_file() else None


def marked_source_from_cache(case, app: str, listing_date: str, cache_dir) -> dict:
    """Write ``case/claims_examined.st96.xml`` (and its provenance, ``claims_examined.st96.json``) from the cached
    xmlarchive of the claims document (CLM) dated ``listing_date`` in application ``app``: the document the event's
    listing was taken from, with its Del/Ins markings. No network: a document list or archive not in the cache is
    reported as missing (what a paced ODP request would have to fetch). Returns a status dict."""
    import hashlib
    import io
    import json
    import tarfile
    from pathlib import Path
    case, out = Path(case), {"app": app, "listing_date": listing_date}
    url = ODP_DOCUMENTS.format(app=app)
    raw = _cached(cache_dir, url)
    if raw is None:
        return out | {"status": "missing", "needs": url}
    bag = json.loads(raw.decode("utf-8")).get("documentBag") or []
    docs = [d for d in bag if d.get("documentCode") == "CLM" and str(d.get("officialDate", ""))[:10] == listing_date]
    if len(docs) != 1:
        return out | {"status": f"{len(docs)} CLM documents dated {listing_date} in the document list"}
    d = docs[0]
    opts = {o.get("mimeTypeIdentifier"): o.get("downloadUrl") for o in d.get("downloadOptionBag") or []}
    out |= {"document": d.get("documentIdentifier"), "formats": sorted(k for k in opts if k)}
    if "XML" not in opts:
        return out | {"status": "the claims document has no XML format (PDF only): no marked source"}
    xurl = opts["XML"]
    arc = _cached(cache_dir, xurl)
    if arc is None:
        return out | {"status": "missing", "needs": xurl}
    with tarfile.open(fileobj=io.BytesIO(arc)) as tf:
        mem = [m for m in tf.getmembers() if m.isfile() and m.name.lower().endswith(".xml")]
        if len(mem) != 1:
            return out | {"status": f"{len(mem)} XML files in the archive"}
        xml = tf.extractfile(mem[0]).read().decode("utf-8")
        name = mem[0].name
    if not is_st96_claims(xml):
        return out | {"status": "the archive's XML is not an ST.96 claims document"}
    from .event import write_atomic
    write_atomic(case / MARKED_FILE, xml)
    meta = {"application": app, "document_code": "CLM", "document": d.get("documentIdentifier"),
            "official_date": listing_date, "url": xurl, "archive_member": name,
            "archive_sha256": hashlib.sha256(arc).hexdigest(),
            "obtained": "from the response cache of the paced USPTO ODP path that built the event folder "
                        "(oa-3 loader/netgate); no new request",
            "markings": {"struck": len(re.findall(r"<com:Del\b", xml)), "inserted": len(re.findall(r"<com:Ins\b", xml))}}
    write_atomic(case / MARKED_META, json.dumps(meta, indent=1))
    return out | {"status": "written", **meta["markings"]}
