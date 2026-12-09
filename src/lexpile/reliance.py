"""Reliance queries (SPEC §11): what a sentence rests on, how firm that is, what a failed
source takes down, and what to work on next.

The inference graph is a justification-based truth maintenance structure: each inference
records what a conclusion was directly derived from. `basis` computes the assumption-based
view from it: for each sentence, the minimal sets of leaves it ultimately rests on, one set
per independent line of argument.
"""

from __future__ import annotations

from .packs import PackError, load_pack
from .validate import OPEN_DOUBT, all_premises, validate

# Weakest first. A sentence's standing is the weakest state among what it rests on.
ORDER = ["failed", "rejected", "doubted", "needs_support", "unresolved", "unchecked",
         "assumed", "verified", "hunch", "confirmed"]
_TOP = len(ORDER)  # nothing to check (e.g. a connective)


def _rank(state: str | None) -> int:
    return _TOP if state is None else ORDER.index(state)


def _weakest(states) -> str | None:
    states = list(states)
    return min(states, key=_rank) if states else None


def _index(doc: dict):
    by_id = {s["id"]: s for s in doc["sentences"]}
    concluding: dict[str, list] = {}
    for inf in doc.get("inferences", []):
        concluding.setdefault(inf["conclusion"], []).append(inf)
    doubted_sentences, doubted_inferences = set(), set()
    for d in doc.get("doubts", []):
        if d["status"] in OPEN_DOUBT:
            t = d["target"]
            if t["kind"] in ("sentence", "support"):
                doubted_sentences.add(t["id"])
            elif t["kind"] == "inference":
                doubted_inferences.add(t["id"])
    return by_id, concluding, doubted_sentences, doubted_inferences


def _need(by_id: dict, sid: str) -> dict:
    if sid not in by_id:
        raise KeyError(f"no sentence {sid!r}")
    return by_id[sid]


# --- basis -------------------------------------------------------------------

def _minimal(sets: set) -> set:
    return {a for a in sets if not any(b < a for b in sets)}


def basis(doc: dict, sentence_id: str, limit: int = 256) -> dict:
    """The minimal sets of leaves `sentence_id` rests on. Leaves are support links
    (`support:<sentence>#<index>`), assumed sentences (`assumed:<id>`), declared gaps
    (`gap:<id>`) and sentences asserted with no support and no argument (`posited:<id>`). Each set is one complete, independent line of argument. Each support
    link on a sentence is an independent alternative; links sharing a `group` count as one.
    Sentences whose type is stipulated, an act or non-assertive add no leaf.
    """
    by_id, concluding, _, _ = _index(doc)
    _need(by_id, sentence_id)
    try:
        kinds = {name: t.get("kind") for name, t in load_pack(doc["pack"]).types.items()}
    except (PackError, KeyError):
        kinds = {}
    truncated = False
    memo: dict[str, set] = {}

    def walk(sid: str, stack: tuple) -> set:
        nonlocal truncated
        if sid in memo:
            return memo[sid]
        s = by_id[sid]
        if s.get("declaration") == "assumed":
            out = {frozenset({f"assumed:{sid}"})}
            memo[sid] = out
            return out
        # Each support link is offered as supporting the sentence on its own, so each is a
        # separate alternative. Links sharing a `group` are relied on together and count as one.
        units: dict = {}
        for i, link in enumerate(s.get("support", [])):
            units.setdefault(link.get("group", f"#{i}"), set()).add(f"support:{sid}#{i}")
        extra = {f"gap:{sid}"} if s.get("declaration") == "needs_support" else set()
        infs = concluding.get(sid, [])
        if not units and not extra and not infs and kinds.get(s["type"]) in (None, "posited"):
            extra = {f"posited:{sid}"}  # asserted with nothing behind it: the argument's own starting point
        owns = {frozenset(u | extra) for u in units.values()} or {frozenset(extra)}
        if not infs:
            memo[sid] = _minimal(owns)
            return memo[sid]
        alternatives: set = set()
        for inf in infs:
            step = {f"gap:{inf['id']}"} if inf.get("declaration") == "needs_support" else set()
            combos = {frozenset(o | step) for o in owns}
            for p in all_premises(inf):
                if p in stack or p not in by_id:
                    continue  # cycles and dangling references are the validator's to report
                combos = {c | x for c in combos for x in walk(p, stack + (sid,))}
                if len(combos) > limit:
                    combos = set(sorted(combos, key=lambda c: (len(c), sorted(c)))[:limit])
                    truncated = True
            alternatives |= combos
        out = _minimal(alternatives)
        memo[sid] = out
        return out

    sets = walk(sentence_id, ())
    return {
        "sentence": sentence_id,
        "sets": sorted((sorted(s) for s in sets), key=lambda s: (len(s), s)),
        "truncated": truncated,
    }


# --- standing ----------------------------------------------------------------

def standing(doc: dict, sentence_id: str) -> dict:
    """A sentence's own state and the state it inherits from everything it rests on.
    `own` looks only at the sentence: its declaration, its support links, open doubts on it.
    `inherited` is the weakest state on its strongest line of argument."""
    by_id, concluding, doubted_s, doubted_i = _index(doc)
    _need(by_id, sentence_id)
    memo: dict[str, str | None] = {}

    def own(sid: str) -> str | None:
        s = by_id[sid]
        states = [l.get("verification", {}).get("status", "unchecked") for l in s.get("support", [])]
        declaration = s.get("declaration", "asserted")
        if declaration != "asserted":
            states.append(declaration)
        if sid in doubted_s:
            states.append("doubted")
        return _weakest(states)

    def step(inf: dict) -> str | None:
        states = []
        st = inf.get("verification", {}).get("status")
        if st in ("failed", "rejected"):
            states.append(st)
        if inf.get("declaration") == "needs_support":
            states.append("needs_support")
        if inf["id"] in doubted_i:
            states.append("doubted")
        return _weakest(states)

    def inherited(sid: str, stack: tuple) -> str | None:
        if sid in memo:
            return memo[sid]
        mine = own(sid)
        lines = []
        for inf in concluding.get(sid, []):
            parts = [step(inf)] + [inherited(p, stack + (sid,)) for p in all_premises(inf)
                                   if p in by_id and p not in stack]
            parts = [p for p in parts if p is not None]
            lines.append(_weakest(parts))
        result = mine
        if lines:
            best = max(lines, key=_rank)  # the strongest line of argument carries the sentence
            result = _weakest([x for x in (mine, best) if x is not None])
        memo[sid] = result
        return result

    mine, inh = own(sentence_id), inherited(sentence_id, ())
    held_back_by = []
    if _rank(inh) < _rank(mine):
        seen, todo = set(), [sentence_id]
        while todo:
            for inf in concluding.get(todo.pop(), []):
                if step(inf) == inh:
                    held_back_by.append(inf["id"])
                for p in all_premises(inf):
                    if p in by_id and p not in seen:
                        seen.add(p)
                        todo.append(p)
                        if own(p) == inh:
                            held_back_by.append(p)
    return {"sentence": sentence_id, "own": mine, "inherited": inh,
            "held_back_by": sorted(set(held_back_by))}


# --- errata ------------------------------------------------------------------

def errata(doc: dict, source_id: str) -> dict:
    """If `source_id` turned out to be wrong, which sentences fall (every line of argument
    uses it) and which are only weakened (another complete line remains)?"""
    if not any(s["id"] == source_id for s in doc["sources"]):
        raise KeyError(f"no source {source_id!r}")
    hit = {f"support:{s['id']}#{i}"
           for s in doc["sentences"] for i, l in enumerate(s.get("support", []))
           if l["source"] == source_id}
    fall, weakened, uncertain = [], [], []
    for s in doc["sentences"]:
        b = basis(doc, s["id"])
        touched = [bool(hit & set(x)) for x in b["sets"]]
        if not any(touched):
            continue
        if b["truncated"]:
            uncertain.append(s["id"])
        elif all(touched):
            fall.append(s["id"])
        else:
            weakened.append(s["id"])
    return {"source": source_id, "links": sorted(hit), "fall": fall, "weakened": weakened,
            "uncertain": uncertain}


# --- work queue --------------------------------------------------------------

def work_queue(doc: dict) -> list[dict]:
    """Everything that stands between the document and `file` level, premises before the
    conclusions that rest on them, so fixing in order never has to be redone."""
    report = validate(doc, level="file")
    by_id, concluding, _, _ = _index(doc)
    position = {s["id"]: n for n, s in enumerate(doc["sentences"])}
    inf_conclusion = {i["id"]: i["conclusion"] for i in doc.get("inferences", [])}
    depth_memo: dict[str, int] = {}

    def depth(sid: str, stack: tuple = ()) -> int:
        if sid in depth_memo:
            return depth_memo[sid]
        deps = [p for inf in concluding.get(sid, []) for p in all_premises(inf)
                if p in by_id and p not in stack]
        depth_memo[sid] = 1 + max((depth(p, stack + (sid,)) for p in deps), default=-1)
        return depth_memo[sid]

    items: dict[tuple, dict] = {}
    for i in report.errors:
        if i.doubt:
            key, anchor = ("doubt", i.doubt), i.sentence or inf_conclusion.get(i.inference or "")
        elif i.inference:
            key, anchor = ("inference", i.inference), inf_conclusion.get(i.inference) or i.sentence
        elif i.sentence:
            key, anchor = ("sentence", i.sentence), i.sentence
        else:
            key, anchor = ("document", ""), None
        item = items.setdefault(key, {"kind": key[0], "id": key[1], "anchor": anchor, "reasons": []})
        item["reasons"].append({"code": i.code, "message": i.message})

    kind_order = {"document": 0, "sentence": 1, "inference": 2, "doubt": 3}

    def sort_key(item):
        a = item["anchor"]
        if a not in position:
            return (-1, -1, kind_order[item["kind"]], item["id"])
        return (depth(a), position[a], kind_order[item["kind"]], item["id"])

    out = sorted(items.values(), key=sort_key)
    for item in out:
        if item["anchor"] is None or item["anchor"] == item["id"]:
            item.pop("anchor")
        if item["kind"] == "document":
            item.pop("id")
    return out
