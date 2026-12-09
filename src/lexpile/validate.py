"""The generic validator. Knows nothing about law: it enforces whatever the pack says."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .model import fingerprint, schema_errors
from .packs import Pack, PackError, _walk_requirements, load_pack

LEVELS = ("draft", "review", "file")

# Verification progression (SPEC §5.2). Higher = further along.
PROGRESS = {"unchecked": 0, "unresolved": 0, "verified": 1, "hunch": 2, "confirmed": 3}
TERMINAL_BAD = {"failed", "rejected"}

# Doubt lifecycle (SPEC §7).
OPEN_DOUBT = {"open", "sustained"}
CLOSED_DOUBT = {"refuted", "addressed", "accepted"}
ATTACKS = {"undermine", "undercut", "rebut"}

# Openings that lean on a neighbouring sentence (English only; advice, never an error).
_LEANS = re.compile(
    r"^(they|he|she)\b"
    r"|^it\s+(?!is\s+(well|settled|undisputed|clear|true|not\s+disputed)\b)"
    r"|^(this|that|these|those)\s+(is|are|was|were|does|do|did|would|will|can|cannot|could|may|must|means|shows|"
    r"follows|holds|fails|has|have|therefore|thus|also|then)\b"
    r"|^(on|in|under|by|for|from|with|given|if|as)\s+(that|this|these|those|such)\b(?!\s+(application|claim|claims|"
    r"reference|rejection|case|section|court|action|document|paper|patent)\b)"
    r"|^(the (former|latter)|as such|likewise|similarly|the same)\b", re.IGNORECASE)


@dataclass
class Issue:
    code: str
    severity: str  # error | warning | info
    message: str
    sentence: str | None = None
    attack: str | None = None  # undermine | undercut | rebut (SPEC §12)
    inference: str | None = None
    doubt: str | None = None

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class Report:
    level: str
    pack: str | None
    issues: list[Issue] = field(default_factory=list)

    @property
    def errors(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def for_sentence(self, sid: str) -> list[Issue]:
        return [i for i in self.issues if i.sentence == sid]

    def for_inference(self, iid: str) -> list[Issue]:
        return [i for i in self.issues if i.inference == iid]

    def for_doubt(self, did: str) -> list[Issue]:
        return [i for i in self.issues if i.doubt == did]

    def to_dict(self) -> dict:
        return {
            "level": self.level,
            "pack": self.pack,
            "ok": self.ok,
            "counts": {
                s: sum(1 for i in self.issues if i.severity == s) for s in ("error", "warning", "info")
            },
            "issues": [i.to_dict() for i in self.issues],
        }


def _status(item: dict) -> str:
    return item.get("verification", {}).get("status", "unchecked")


def _check_requirement(req, sentence, sources, by_id, premises, has_inference) -> list[Issue]:
    """Issues that make `req` fail for `sentence`, given the premises of ONE inference
    concluding at it (empty if none). Empty list = satisfied."""
    sid = sentence["id"]
    if "any_of" in req:
        attempts = [_check_requirement(r, sentence, sources, by_id, premises, has_inference) for r in req["any_of"]]
        if any(not a for a in attempts):
            return []
        first = attempts[0][0]
        alternatives = " OR ".join(a[0].message for a in attempts)
        return [Issue("missing-alternative", "error", f"none of the alternatives hold: {alternatives}", sid, first.attack)]

    if "support" in req:
        spec = req["support"]
        kinds = set(spec["kinds"])
        need = spec.get("min", 1)
        links = [
            l for l in sentence.get("support", [])
            if l["source"] in sources and sources[l["source"]]["kind"] in kinds
        ]
        out = []
        if len(links) < need:
            out.append(Issue(
                "missing-support", "error",
                f"needs at least {need} support link(s) to a source of kind {sorted(kinds)}, has {len(links)}",
                sid, "undermine",
            ))
        for l in links:
            if spec.get("search"):
                # A claim about a whole source (e.g. an absence) rests on a search record, not a pinpoint.
                if not (l.get("whole_source") and "search" in l):
                    out.append(Issue("missing-search", "error",
                                     f"support from {l['source']!r} must be whole_source with a search record",
                                     sid, "undermine"))
                continue
            if spec.get("locator") and "locator" not in l:
                out.append(Issue("missing-locator", "error",
                                 f"support from {l['source']!r} needs a locator", sid, "undermine"))
            if spec.get("quote") and "quote" not in l:
                out.append(Issue("missing-quote", "error",
                                 f"support from {l['source']!r} needs a quote", sid, "undermine"))
        return out

    if "premises" in req:
        spec = req["premises"]
        types = set(spec["types"])
        need = spec.get("min", 1)
        have = [p for p in premises if p in by_id and by_id[p]["type"] in types]
        if len(have) < need:
            where = "an inference with" if has_inference else "an inference concluding here, with"
            return [Issue(
                "missing-premise", "error",
                f"needs {where} at least {need} premise(s) of type {sorted(types)}, has {len(have)}",
                sid, "undercut",
            )]
        return []

    return []


def _check_sentence_requirements(s, tdef, sources, by_id, concluding) -> list[Issue]:
    """A sentence passes if its support requirements hold and at least ONE inference concluding
    at it satisfies all premise requirements (each argument must be complete on its own)."""
    reqs = tdef.get("requires", [])
    if not reqs:
        return []
    candidates = [inf["premises"] for inf in concluding] or [[]]
    best = None
    for premises in candidates:
        issues = []
        for req in reqs:
            issues += _check_requirement(req, s, sources, by_id, premises, bool(concluding))
        if not issues:
            return []
        if best is None or len(issues) < len(best):
            best = issues
    return best


def _rests_on_kind(sentence, kinds, sources) -> bool:
    return any(l["source"] in sources and sources[l["source"]]["kind"] in kinds for l in sentence.get("support", []))


def _check_scheme(inf, scheme, by_id, sources) -> list[Issue]:
    """Slot counts a scheme demands of an inference's premises and side premises. A slot with
    `kinds` counts only sentences that cite a source of one of those kinds."""
    out = []
    for field_name, label in (("premises", "premise"), ("side_premises", "side premise")):
        ids = inf.get(field_name, [])
        for slot in scheme.get(field_name, []):
            types = set(slot["types"])
            need = slot.get("min", 1)
            have = [p for p in ids if p in by_id and by_id[p]["type"] in types]
            kinds = set(slot.get("kinds", []))
            if kinds:
                have = [p for p in have if _rests_on_kind(by_id[p], kinds, sources)]
            if len(have) < need:
                what = slot.get("description") or f"of type {sorted(types)}"
                if kinds:
                    what += f" (citing a source of kind {sorted(kinds)})"
                out.append(Issue(
                    f"scheme-missing-{label.replace(' ', '-')}", "error",
                    f"scheme {inf['scheme']!r} needs at least {need} {label}(s) {what}, has {len(have)}",
                    inf["conclusion"], "undercut", inf["id"],
                ))
    return out


def _find_cycles(ids: list[str], rests_on: dict) -> list[list[str]]:
    WHITE, GREY, BLACK = 0, 1, 2
    color = {i: WHITE for i in ids}
    cycles, stack = [], []

    def visit(sid):
        color[sid] = GREY
        stack.append(sid)
        for dep in sorted(rests_on.get(sid, ())):
            if dep not in color:
                continue
            if color[dep] == GREY:
                cycles.append(stack[stack.index(dep):] + [dep])
            elif color[dep] == WHITE:
                visit(dep)
        stack.pop()
        color[sid] = BLACK

    for i in ids:
        if color[i] == WHITE:
            visit(i)
    return cycles


def all_premises(inf: dict) -> list[str]:
    """Premises and side premises of an inference, in order."""
    return list(inf["premises"]) + list(inf.get("side_premises", []))


def rests_on_map(doc: dict) -> dict[str, set]:
    """sentence id -> ids of the sentences it directly rests on (premises and side premises
    of inferences concluding at it)."""
    out: dict[str, set] = {}
    for inf in doc.get("inferences", []):
        out.setdefault(inf["conclusion"], set()).update(all_premises(inf))
    return out


def target_exists(doc: dict, target: dict) -> bool:
    kind, tid = target["kind"], target["id"]
    if kind == "sentence":
        return any(s["id"] == tid for s in doc["sentences"])
    if kind == "inference":
        return any(i["id"] == tid for i in doc.get("inferences", []))
    if kind == "doubt":
        return any(d["id"] == tid for d in doc.get("doubts", []))
    for s in doc["sentences"]:
        if s["id"] == tid:
            return 0 <= target.get("index", -1) < len(s.get("support", []))
    return False


def validate(doc: dict, level: str = "draft", pack: Pack | None = None) -> Report:
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    report = Report(level=level, pack=doc.get("pack") if isinstance(doc, dict) else None)
    add = report.issues.append
    filing = level == "file"
    gap = "error" if filing else "warning"  # known gaps warn while drafting, block filing

    # 1. Shape
    errs = schema_errors(doc)
    if errs:
        for path, msg in errs:
            add(Issue("schema", "error", f"{path}: {msg}"))
        return report

    # 2. Pack
    if pack is None:
        try:
            pack = load_pack(doc["pack"])
        except PackError as e:
            add(Issue("pack", "error", str(e)))
            return report
    report.pack = pack.ref

    sentences = doc["sentences"]
    inferences = doc.get("inferences", [])
    sources_list = doc["sources"]
    sections = doc.get("sections", [])
    scopes_list = doc.get("scopes", [])
    doubts = doc.get("doubts", [])
    issues_list = doc.get("issues", [])

    # 3. Identity
    for label, items in (("sentence", sentences), ("inference", inferences), ("source", sources_list),
                         ("section", sections), ("scope", scopes_list), ("doubt", doubts), ("issue", issues_list)):
        seen = set()
        for item in items:
            if item["id"] in seen:
                add(Issue("duplicate-id", "error", f"duplicate {label} id {item['id']!r}",
                          item["id"] if label == "sentence" else None,
                          inference=item["id"] if label == "inference" else None,
                          doubt=item["id"] if label == "doubt" else None))
            seen.add(item["id"])
    sentence_ids = {s["id"] for s in sentences}
    for inf in inferences:
        if inf["id"] in sentence_ids:
            add(Issue("duplicate-id", "error", f"inference id {inf['id']!r} is also a sentence id", inference=inf["id"]))

    by_id = {s["id"]: s for s in sentences}
    sources = {s["id"]: s for s in sources_list}
    section_ids = {s["id"] for s in sections}
    scopes = {s["id"]: s for s in scopes_list}

    for src in sources_list:
        if src["kind"] not in pack.source_kinds:
            add(Issue("unknown-source-kind", "error",
                      f"source {src['id']!r} has kind {src['kind']!r}, not defined by {pack.ref}"))

    # 4. Scopes (SPEC §6): assumptions live inside the scope; its conclusion lives outside
    scope_assumptions = set()
    for sc in scopes_list:
        for a in sc["assumptions"]:
            s = by_id.get(a)
            if s is None:
                add(Issue("dangling-reference", "error", f"scope {sc['id']!r} names unknown sentence {a!r}"))
            elif s.get("scope") != sc["id"] or s.get("declaration") != "assumed":
                add(Issue("scope-assumption", "error",
                          f"an assumption of scope {sc['id']!r} must be in that scope and declared 'assumed'", a))
            else:
                scope_assumptions.add(a)
        c = sc.get("conclusion")
        if c is not None:
            if c not in by_id:
                add(Issue("dangling-reference", "error", f"scope {sc['id']!r} names unknown conclusion {c!r}"))
            elif by_id[c].get("scope") == sc["id"]:
                add(Issue("scope-conclusion", "error",
                          f"the conclusion of scope {sc['id']!r} must sit outside the scope", c))

    # 5. Inferences
    concluding: dict[str, list] = {}
    for inf in inferences:
        iid = inf["id"]
        conclusion = by_id.get(inf["conclusion"])
        if conclusion is None:
            add(Issue("dangling-reference", "error", f"conclusion names unknown sentence {inf['conclusion']!r}", inference=iid))
        else:
            concluding.setdefault(inf["conclusion"], []).append(inf)
            ctype = pack.types.get(conclusion["type"], {})
            if "inference" in ctype.get("forbids", []):
                add(Issue("forbidden-field", "error",
                          f"type {conclusion['type']!r} may not be the conclusion of an inference",
                          inf["conclusion"], inference=iid))
        for p in all_premises(inf):
            if p == inf["conclusion"]:
                add(Issue("self-reference", "error", "an inference lists its conclusion as a premise", inference=iid))
            elif p not in by_id:
                add(Issue("dangling-reference", "error", f"premise names unknown sentence {p!r}", inference=iid))
            elif conclusion is not None:
                # Scope visibility: what was shown under an assumption may be cited only inside
                # that scope, or by the inference that concludes the scope.
                ps = by_id[p].get("scope")
                if ps and ps != conclusion.get("scope") and scopes.get(ps, {}).get("conclusion") != inf["conclusion"]:
                    add(Issue("scope-leak", "error",
                              f"premise {p!r} holds only inside scope {ps!r} and cannot be cited from outside it",
                              inf["conclusion"], "undercut", iid))
        both = set(inf["premises"]) & set(inf.get("side_premises", []))
        if both:
            add(Issue("duplicate-premise", "error",
                      f"{sorted(both)} listed as both premise and side premise", inference=iid))
        if "scheme" in inf:
            scheme = pack.schemes.get(inf["scheme"])
            if scheme is None:
                add(Issue("unknown-scheme", "error",
                          f"scheme {inf['scheme']!r} is not declared by {pack.ref}", inf["conclusion"], "undercut", iid))
            else:
                for issue in _check_scheme(inf, scheme, by_id, sources):
                    add(issue)
        if inf.get("declaration") == "needs_support":
            add(Issue("inference-needs-support", gap, "this step is marked as an open gap",
                      inf["conclusion"], "undercut", iid))

    used_sources = set()

    # 6. Per sentence
    for s in sentences:
        sid = s["id"]
        tdef = pack.types.get(s["type"])
        if tdef is None:
            add(Issue("unknown-type", "error", f"type {s['type']!r} is not defined by {pack.ref}", sid))
        if "section" in s and s["section"] not in section_ids:
            add(Issue("unknown-section", "error", f"section {s['section']!r} does not exist", sid))
        if "scope" in s and s["scope"] not in scopes:
            add(Issue("unknown-scope", "error", f"scope {s['scope']!r} does not exist", sid))

        for link in s.get("support", []):
            used_sources.add(link["source"])
            if link["source"] not in sources:
                add(Issue("unknown-source", "error", f"support cites unknown source {link['source']!r}", sid, "undermine"))

        for ref in s.get("challenges", []):
            if ref == sid:
                add(Issue("self-reference", "error", "challenges lists the sentence itself", sid))
            elif ref not in by_id:
                add(Issue("dangling-reference", "error", f"challenges names unknown sentence {ref!r}", sid))

        if tdef is None:
            continue
        for forbidden in tdef.get("forbids", []):
            if forbidden != "inference" and s.get(forbidden):
                add(Issue("forbidden-field", "error", f"type {s['type']!r} may not have {forbidden}", sid))

        declared = tdef.get("attributes", {})
        for name, value in s.get("attrs", {}).items():
            if name not in declared:
                add(Issue("unknown-attribute", "error", f"type {s['type']!r} has no attribute {name!r}", sid))
            elif value not in declared[name]["values"]:
                add(Issue("invalid-attribute", "error",
                          f"{name!r} must be one of {declared[name]['values']}, not {value!r}", sid))

        declaration = s.get("declaration", "asserted")
        if declaration == "assumed":
            # Taken as given: no support is demanded, but it must be visibly scoped.
            if sid not in scope_assumptions:
                add(Issue("unscoped-assumption", gap,
                          "assumed outright; list it as the assumption of a scope or support it", sid, "undermine"))
        elif declaration == "needs_support":
            add(Issue("needs-support", gap, "marked as an open gap", sid, "undermine"))
        else:
            for issue in _check_sentence_requirements(s, tdef, sources, by_id, concluding.get(sid, [])):
                add(issue)

    # 7. Graph
    rests_on = rests_on_map(doc)
    for cycle in _find_cycles([s["id"] for s in sentences], rests_on):
        add(Issue("cycle", "error", "dependency cycle: " + " -> ".join(cycle), cycle[0]))

    # 8. Verification status
    for s in sentences:
        tdef = pack.types.get(s["type"])
        exportable = bool(tdef and tdef.get("exportable", True))
        for link in s.get("support", []):
            st = _status(link)
            where = f"support from {link['source']!r}"
            checks = link.get("verification", {}).get("checks", {})
            if PROGRESS.get(st, 0) >= PROGRESS["verified"]:
                failed = sorted(k for k, v in checks.items() if v == "fail")
                open_ = sorted(k for k, v in checks.items() if v == "unresolved")
                if failed or (open_ and st == "verified"):
                    add(Issue("check-inconsistent", "error",
                              f"{where} is {st} but its checks {failed + open_} did not pass", s["id"], "undermine"))
                elif open_:
                    # A person or model judged support, but a mechanical check could not be run.
                    add(Issue("check-unresolved", "warning",
                              f"{where} is {st}, but {open_} could not be checked mechanically", s["id"], "undermine"))
            if st in TERMINAL_BAD:
                add(Issue(f"support-{st}", "error", f"{where} is marked {st}", s["id"], "undermine"))
                continue
            if st == "unresolved" and level == "draft":
                add(Issue("support-unresolved", "warning",
                          f"{where} could not be found or reached by the resolver; this is not evidence it is wrong",
                          s["id"], "undermine"))
            if not exportable:
                continue
            if level in ("review", "file") and PROGRESS[st] < PROGRESS["verified"]:
                add(Issue("unverified", "error", f"{where} has not been mechanically verified", s["id"], "undermine"))
            elif filing and PROGRESS[st] < PROGRESS["confirmed"]:
                add(Issue("unconfirmed", "error",
                          f"{where} is {st}; a human must confirm it supports the sentence", s["id"], "undermine"))
    for inf in inferences:
        st = _status(inf)
        if st in TERMINAL_BAD:
            add(Issue(f"inference-{st}", "error", f"inference is marked {st}", inf["conclusion"], "undercut", inf["id"]))

    # 9. Doubts (SPEC §7)
    for d in doubts:
        did, target, status = d["id"], d["target"], d["status"]
        attack = d.get("kind") if d.get("kind") in ATTACKS else None
        on_sentence = target["id"] if target["kind"] in ("sentence", "support") else None
        on_inference = target["id"] if target["kind"] == "inference" else None
        if target["kind"] == "doubt" and target["id"] == did:
            add(Issue("self-reference", "error", "a doubt targets itself", doubt=did))
            continue
        if not target_exists(doc, target):
            add(Issue("dangling-reference", "error", f"doubt targets a missing {target['kind']} {target['id']!r}", doubt=did))
            continue
        if "target_fingerprint" in d and d["target_fingerprint"] != fingerprint(doc, target):
            add(Issue("stale-doubt", "warning", "the target changed after this doubt was raised; re-read it",
                      on_sentence, inference=on_inference, doubt=did))
        resolution = d.get("resolution", {})
        if status in OPEN_DOUBT:
            add(Issue("open-doubt", gap, f"{status} doubt: {d['text']}", on_sentence, attack, on_inference, did))
            continue
        for ref in resolution.get("sentences", []):
            if ref not in by_id:
                add(Issue("dangling-reference", "error", f"resolution names unknown sentence {ref!r}", doubt=did))
        if status == "refuted" and not (resolution.get("note") or resolution.get("sentences")):
            add(Issue("doubt-resolution", "error", "a refuted doubt must say what answers it (note or sentences)", doubt=did))
        if status in ("addressed", "accepted") and not resolution.get("note"):
            add(Issue("doubt-resolution", "error", f"an {status} doubt needs a resolution note", doubt=did))
        human = d.get("resolved_by", {}).get("kind") == "human"
        if status == "accepted" and not human:
            add(Issue("doubt-acceptance", "error", "only a human may accept a residual doubt", doubt=did))
        elif filing and not human:
            add(Issue("doubt-closure-unconfirmed", "error",
                      f"doubt was marked {status} without a human; a human must confirm the closure",
                      on_sentence, attack, on_inference, did))

    # 9b. Issues (SPEC §7a): what the document must answer, and whether it does
    issue_ids = {i["id"] for i in issues_list}
    resolved: dict[str, list] = {}
    for s in sentences:
        for ref in s.get("resolves", []):
            if ref not in issue_ids:
                add(Issue("dangling-reference", "error", f"resolves names unknown issue {ref!r}", s["id"]))
                continue
            kind = pack.types.get(s["type"], {}).get("kind")
            if kind not in (None, "derived", "act"):
                add(Issue("cannot-resolve", "error",
                          f"a {s['type']} ({kind}) cannot dispose of an issue; use a conclusion or a procedural act", s["id"]))
            resolved.setdefault(ref, []).append(s["id"])
    for issue in issues_list:
        if "ground" in issue and pack.grounds and issue["ground"] not in pack.grounds:
            add(Issue("unknown-ground", "error", f"issue {issue['id']!r}: {pack.ref} declares no situation {issue['ground']!r}"))
        for ref in issue.get("raised_by", []):
            if ref not in by_id:
                add(Issue("dangling-reference", "error", f"issue {issue['id']!r}: raised_by names unknown sentence {ref!r}"))
        if issue["id"] not in resolved:
            add(Issue("unresolved-issue", gap, f"issue {issue['id']!r} ({issue['title']}) has no sentence that resolves it"))

    # 9c. Advice: a sentence should read correctly on its own (SPEC §3.5, rule 5)
    for s in sentences:
        if pack.types.get(s["type"], {}).get("kind") != "non_assertive" and _LEANS.match(s["text"].strip()):
            add(Issue("leans-on-context", "info",
                      "opens with a word that points at another sentence; a reviewer shown only this sentence could misread it",
                      s["id"]))

    # 10. Advice: a sentence of a type that other types exist to rest on, but that nothing rests on
    relied_on = {p for inf in inferences for p in all_premises(inf)}
    relied_on |= {c for s in sentences for c in s.get("challenges", [])}
    premise_types = set()

    def collect(req):
        if "premises" in req:
            premise_types.update(req["premises"]["types"])

    for tdef in pack.types.values():
        _walk_requirements(tdef.get("requires", []), collect)
    for scheme in pack.schemes.values():
        for slot in scheme.get("premises", []) + scheme.get("side_premises", []):
            premise_types.update(slot["types"])
    for s in sentences:
        declared = pack.types.get(s["type"], {}).get("attributes", {})
        for name, value in s.get("attrs", {}).items():
            if value in declared.get(name, {}).get("needs_answer", []) and s["id"] not in relied_on:
                add(Issue("unanswered", gap,
                          f"marked {name}: {value}, but no inference or challenge answers it", s["id"]))
    for s in sentences:
        if (s["type"] in premise_types and s["id"] not in relied_on
                and not pack.types.get(s["type"], {}).get("standalone")):
            add(Issue("unused-premise", "warning",
                      f"nothing relies on this {s['type']}; use it as a premise or remove it", s["id"]))
    for src in sources_list:
        if src["id"] not in used_sources:
            add(Issue("unused-source", "warning", f"source {src['id']!r} is never cited"))

    return report
