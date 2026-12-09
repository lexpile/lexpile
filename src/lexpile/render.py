"""Template-only rendering (SPEC §13). Adds citations and joins sentences; writes no words of its own."""

from __future__ import annotations

from .packs import Pack, load_pack
from .validate import Report, validate

_TERMINAL = ".!?:"


def pin_text(locator: dict) -> str:
    scheme = locator["scheme"]
    if scheme == "section":
        return f"§ {locator['section']}"
    if scheme == "col-line":
        return f"col. {locator['col']}, ll. {locator['lines']}"
    if scheme == "paragraph":
        return f"¶ [{locator['para']}]"
    if scheme == "page":
        return str(locator["page"])
    return str(locator["text"])


def format_citation(source: dict, locator: dict | None, templates: dict, first_use: bool) -> str:
    cite = source["citation"] if first_use or not source.get("short") else source["short"]
    if "{pin}" in cite:
        if locator:
            return cite.replace("{pin}", pin_text(locator))
        return cite.replace(", {pin}", "").replace(" {pin}", "").replace("{pin}", "")
    if not locator:
        return cite
    template = templates.get(locator["scheme"])
    if not template:
        return f"{cite}, {pin_text(locator)}"
    fields = {k: v for k, v in locator.items() if k != "scheme"}
    return template.format(cite=cite, **fields)


_CLOSERS = "”’\"')"


def _end_sentence(text: str) -> str:
    """Ensure terminal punctuation; a trailing closing quote gets the period inside it (US style)."""
    text = text.strip()
    core = text.rstrip(_CLOSERS)
    if core and core[-1] in _TERMINAL:
        return text
    tail = text[len(core):]
    if tail and tail[0] in "”’\"'":
        return core + "." + tail
    return text + "."


def _sentence_prose(s: dict, pack: Pack, sources: dict, used: set) -> str:
    text = _end_sentence(s["text"])
    default = pack.types.get(s["type"], {}).get("signal", "")
    runs: list = []  # [signal, [citations]]; a new citation sentence starts where the signal changes
    for link in s.get("support", []):
        src = sources.get(link["source"])
        if src is None:
            continue
        first = link["source"] not in used
        used.add(link["source"])
        c = format_citation(src, link.get("locator"), pack.citation_templates, first)
        signal = link.get("signal", default)
        if runs and runs[-1][0] == signal:
            if c not in runs[-1][1]:
                runs[-1][1].append(c)
        else:
            runs.append([signal, [c]])
    for signal, cites in runs:
        cite_sentence = "; ".join(cites)
        if signal:
            cite_sentence = f"{signal} {cite_sentence}"
        text += f" {cite_sentence[0].upper()}{cite_sentence[1:]}."
    return text


def _grouped(doc: dict):
    """Yield (heading or None, [sentences]) in document order."""
    headings = {sec["id"]: sec["heading"] for sec in doc.get("sections", [])}
    order = [sec["id"] for sec in doc.get("sections", [])]
    buckets: dict = {None: []}
    for sid in order:
        buckets[sid] = []
    for s in doc["sentences"]:
        buckets.setdefault(s.get("section"), []).append(s)
    if buckets[None]:
        yield None, buckets[None]
    for sid in order:
        if buckets[sid]:
            yield headings[sid], buckets[sid]


def render_filing(doc: dict, pack: Pack | None = None) -> str:
    pack = pack or load_pack(doc["pack"])
    sources = {s["id"]: s for s in doc["sources"]}
    used: set = set()
    out = [f"# {doc['title']}", ""]
    for heading, sentences in _grouped(doc):
        # Assumptions are hypotheses, not assertions: they are never printed as statements.
        visible = [s for s in sentences if pack.types.get(s["type"], {}).get("exportable", True)
                   and s.get("declaration") != "assumed"]
        if not visible:
            continue
        if heading:
            out += [f"## {heading}", ""]
        paragraph, label = [], visible[0].get("para")
        for s in visible:
            if s.get("para") != label and paragraph:  # a new paragraph starts where the label changes
                out += [" ".join(paragraph), ""]
                paragraph = []
            label = s.get("para")
            paragraph.append(_sentence_prose(s, pack, sources, used))
        out += [" ".join(paragraph), ""]
    return "\n".join(out).rstrip() + "\n"


def _status(link: dict) -> str:
    return link.get("verification", {}).get("status", "unchecked")


def render_audit(doc: dict, pack: Pack | None = None, report: Report | None = None, level: str = "review") -> str:
    pack = pack or load_pack(doc["pack"])
    report = report or validate(doc, level=level, pack=pack)
    sources = {s["id"]: s for s in doc["sources"]}
    inferences = doc.get("inferences", [])
    concluding: dict = {}
    for inf in inferences:
        concluding.setdefault(inf["conclusion"], []).append(inf)

    type_counts: dict = {}
    status_counts: dict = {}
    for s in doc["sentences"]:
        type_counts[s["type"]] = type_counts.get(s["type"], 0) + 1
        for link in s.get("support", []):
            st = _status(link)
            status_counts[st] = status_counts.get(st, 0) + 1
    rc = report.to_dict()["counts"]

    out = [
        f"# Audit: {doc['title']}",
        "",
        f"Pack: {report.pack} · Check level: {report.level} · "
        f"{'PASSES' if report.ok else 'DOES NOT PASS'}",
        "",
        "| Measure | Count |",
        "| --- | --- |",
        f"| Sentences | {len(doc['sentences'])} |",
        f"| Inferences | {len(inferences)} |",
    ]
    out += [f"| Type: {t} | {n} |" for t, n in sorted(type_counts.items())]
    out += [f"| Support links {st} | {n} |" for st, n in sorted(status_counts.items())]
    out += [f"| Issues {sev} | {rc[sev]} |" for sev in ("error", "warning", "info")]
    out.append("")

    general = [i for i in report.issues if i.sentence is None]
    if general:
        out += ["## Document issues", ""]
        out += [f"- **{i.severity}** `{i.code}`: {i.message}" for i in general]
        out.append("")

    for heading, sentences in _grouped(doc):
        out += [f"## {heading or '(no section)'}", ""]
        for s in sentences:
            exportable = pack.types.get(s["type"], {}).get("exportable", True)
            tag = "" if exportable else " *(internal, not filed)*"
            if s.get("declaration", "asserted") != "asserted":
                tag += f" *({s['declaration'].replace('_', ' ')})*"
            if s.get("scope"):
                tag += f" *(in scope {s['scope']})*"
            if s.get("attributed_to"):
                tag += f" *(attributed to {s['attributed_to']})*"
            out.append(f"- **{s['id']}** `{s['type']}`{tag}: {s['text']}")
            for link in s.get("support", []):
                src = sources.get(link["source"])
                cite = format_citation(src, link.get("locator"), pack.citation_templates, True) if src else link["source"]
                line = f"    - support: {cite} — **{_status(link)}**"
                v = link.get("verification", {})
                if v.get("by"):
                    line += f" by {v['by']}"
                if v.get("checks"):
                    line += " (" + ", ".join(f"{k}: {val}" for k, val in v["checks"].items()) + ")"
                out.append(line)
                if link.get("whole_source"):
                    search = link.get("search", {})
                    how = search.get("method", "no search recorded")
                    out.append(f"        - whole source; search: {how}")
                if "quote" in link:
                    out.append(f"        - quote: “{link['quote']}”")
            for inf in concluding.get(s["id"], []):
                scheme = f", scheme {inf['scheme']}" if inf.get("scheme") else ""
                side = f"; side premises: {', '.join(inf['side_premises'])}" if inf.get("side_premises") else ""
                out.append(f"    - inferred by {inf['id']} from: {', '.join(inf['premises'])}{side}{scheme}")
            if s.get("challenges"):
                out.append(f"    - disputes: {', '.join(s['challenges'])}")
            prov = s.get("provenance", {})
            who = [f"{k.replace('_', ' ')} {v['name']} ({v['kind']})"
                   for k, v in prov.items() if isinstance(v, dict)]
            if who:
                out.append(f"    - provenance: {'; '.join(who)}")
            for i in report.for_sentence(s["id"]):
                attack = f" [{i.attack}]" if i.attack else ""
                out.append(f"    - ⚠ **{i.severity}** `{i.code}`{attack}: {i.message}")
        out.append("")

    if inferences:
        out += ["## Inferences", ""]
        for inf in inferences:
            scheme = f" \u00b7 scheme: {inf['scheme']}" if inf.get("scheme") else " \u00b7 scheme: (none declared)"
            st = _status(inf)
            side = f" [side: {', '.join(inf['side_premises'])}]" if inf.get("side_premises") else ""
            gap = " \u00b7 *needs support*" if inf.get("declaration") == "needs_support" else ""
            out.append(f"- **{inf['id']}**: {', '.join(inf['premises'])}{side} \u21d2 {inf['conclusion']}{scheme} \u00b7 **{st}**{gap}")
            for i in report.for_inference(inf["id"]):
                out.append(f"    - \u26a0 **{i.severity}** `{i.code}`: {i.message}")
        out.append("")

    if doc.get("scopes"):
        out += ["## Scopes", ""]
        for sc in doc["scopes"]:
            members = [s["id"] for s in doc["sentences"] if s.get("scope") == sc["id"]]
            label = f" ({sc['label']})" if sc.get("label") else ""
            out.append(f"- **{sc['id']}**{label}: assuming {', '.join(sc['assumptions'])}; "
                       f"members {', '.join(members) or '(none)'}; "
                       f"concludes {sc.get('conclusion', '(nothing yet)')}")
        out.append("")

    if doc.get("doubts"):
        out += ["## Doubts", ""]
        for d in doc["doubts"]:
            t = d["target"]
            where = f"{t['kind']} {t['id']}" + (f"#{t['index']}" if "index" in t else "")
            who = f" \u00b7 raised by {d['raised_by']['name']} ({d['raised_by']['kind']})" if d.get("raised_by") else ""
            out.append(f"- **{d['id']}** on {where} \u00b7 {d.get('kind', 'unspecified')} \u00b7 "
                       f"**{d['status']}**{who}: {d['text']}")
            res = d.get("resolution", {})
            if res or d.get("resolved_by"):
                by = d.get("resolved_by")
                closer = f" by {by['name']} ({by['kind']})" if by else ""
                answered = f" Answered by: {', '.join(res['sentences'])}." if res.get("sentences") else ""
                out.append(f"    - resolution{closer}: {res.get('note', '')}{answered}".rstrip())
            for i in report.for_doubt(d["id"]):
                out.append(f"    - \u26a0 **{i.severity}** `{i.code}`: {i.message}")
        out.append("")

    if doc.get("judgments"):
        out += ["## Judgment log", "", f"{len(doc['judgments'])} recorded judgment(s).", ""]
    return "\n".join(out).rstrip() + "\n"


def _who(agent) -> str:
    if isinstance(agent, dict):
        return f"{agent.get('name', '?')} ({agent.get('kind', '?')})"
    return agent or ""


def render_record(doc: dict, pack: Pack | None = None) -> str:
    """The verification record: for every citation, which mechanical checks passed and who judged
    support; every doubt and how it was closed; every issue and what resolves it. It reports what
    is recorded in the document and makes no claim that any court or office rule is met."""
    pack = pack or load_pack(doc["pack"])
    report = validate(doc, level="file", pack=pack)
    sources = {s["id"]: s for s in doc["sources"]}
    judged: dict = {}
    for j in doc.get("judgments", []):
        t = j["target"]
        judged[(t["kind"], t["id"], t.get("index"))] = judged.get((t["kind"], t["id"], t.get("index")), 0) + 1
    out = [f"# Verification record: {doc['title']}", "",
           f"Pack: {report.pack}. State: **{'closed' if report.ok else 'open'}** at filing level "
           f"({len(report.errors)} item(s) outstanding).", "",
           "A human confirmation is recorded as the status `confirmed`. Everything below it was set by a tool or a model.", "",
           "## Citations", "",
           "| Sentence | Citation | Exists | Identity | Pinpoint found | Quote found | Status | By | Judgments logged |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    n = 0
    for s in doc["sentences"]:
        for i, link in enumerate(s.get("support", [])):
            n += 1
            v = link.get("verification", {})
            c = v.get("checks", {})
            src = sources.get(link["source"], {})
            cite = format_citation(src, link.get("locator"), pack.citation_templates, False) if src else link["source"]
            if link.get("whole_source"):
                cite += " (whole source)"
            out.append(f"| {s['id']} | {cite} | "
                       + " | ".join(c.get(k, "not run") for k in ("exists", "identity", "locator", "quote"))
                       + f" | {v.get('status', 'unchecked')} | {v.get('by', '')} | {judged.get(('support', s['id'], i), 0)} |")
    if not n:
        out.append("| (none) | | | | | | | | |")
    out += ["", "## Doubts", ""]
    for d in doc.get("doubts", []):
        t = d["target"]
        where = f"{t['kind']} {t['id']}" + (f"#{t['index']}" if "index" in t else "")
        line = f"- **{d['id']}** on {where}: {d['text']} Status: {d['status']}."
        if d.get("resolution") or d.get("resolved_by"):
            r = d.get("resolution", {})
            line += f" Closed by {_who(d.get('resolved_by')) or 'nobody recorded'}: {r.get('note', '')}".rstrip()
            if r.get("sentences"):
                line += f" (answered by {', '.join(r['sentences'])})"
        out.append(line)
    if not doc.get("doubts"):
        out.append("None recorded.")
    out += ["", "## Issues", ""]
    resolved: dict = {}
    for s in doc["sentences"]:
        for ref in s.get("resolves", []):
            resolved.setdefault(ref, []).append(s["id"])
    for issue in doc.get("issues", []):
        by = ", ".join(resolved.get(issue["id"], [])) or "**nothing**"
        out.append(f"- **{issue['id']}** {issue['title']}: resolved by {by}")
    if not doc.get("issues"):
        out.append("None declared, so completeness against the document being answered was not checked.")
    if report.errors:
        out += ["", "## Outstanding", ""]
        out += [f"- `{i.code}` {i.sentence or i.inference or i.doubt or ''}: {i.message}" for i in report.errors]
    return "\n".join(out).rstrip() + "\n"
