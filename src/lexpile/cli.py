"""Command line: lexpile validate | render | types | query | resolve | migrate | schema."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import reliance
from .model import document_schema, load_document, migrate, save_document
from .ops import describe_pack
from .packs import PackError, load_pack
from .render import render_audit, render_filing, render_record
from .resolve import CaseLawResolver, CourtListenerClient, TextResolver, run_resolvers
from .validate import LEVELS, validate


def _cmd_validate(args) -> int:
    doc = load_document(args.file)
    report = validate(doc, level=args.level)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        for i in report.issues:
            where = f"{i.sentence or i.inference or i.doubt}: " if (i.sentence or i.inference or i.doubt) else ""
            attack = f" [{i.attack}]" if i.attack else ""
            print(f"{i.severity:7} {i.code:22} {where}{i.message}{attack}")
        c = report.to_dict()["counts"]
        verdict = "passes" if report.ok else "does not pass"
        print(f"\n{args.file}: {verdict} at level '{args.level}' "
              f"({c['error']} errors, {c['warning']} warnings)")
    return 0 if report.ok else 1


def _cmd_render(args) -> int:
    doc = load_document(args.file)
    try:
        pack = load_pack(doc["pack"])
    except (PackError, KeyError) as e:
        print(f"cannot render: {e}", file=sys.stderr)
        return 2
    if args.mode == "filing":
        report = validate(doc, level="draft", pack=pack)
        if not report.ok and not args.force:
            print("document has structural errors; run 'lexpile validate' or pass --force", file=sys.stderr)
            return 1
        text = render_filing(doc, pack)
    elif args.mode == "record":
        text = render_record(doc, pack)
    else:
        text = render_audit(doc, pack, level=args.level)
    if args.output:
        Path(args.output).write_text(text, "utf-8")
    else:
        sys.stdout.write(text)
    return 0


def _cmd_types(args) -> int:
    info = describe_pack(args.pack)
    if args.json:
        print(json.dumps(info, indent=2))
        return 0
    print(f"{info['pack']}  (inherits {' > '.join(info['inherits'])})")
    print(f"\nSource kinds: {', '.join(info['source_kinds']) or '(none)'}\n")
    for name, t in info["types"].items():
        flag = ("" if t.get("exportable", True) else "  [internal]") + (f"  ({t['kind']})" if t.get("kind") else "")
        print(f"{name}{flag}\n    {t['description']}")
        for r in t.get("requires", []):
            print(f"    requires {json.dumps(r)}")
        if t.get("forbids"):
            print(f"    forbids {', '.join(t['forbids'])}")
        if t.get("protocol"):
            print(f"    test: {t['protocol']['test']}")
    if info.get("grounds"):
        print("\nSituations")
        for name, g in info["grounds"].items():
            print(f"{name}: {g['title']}\n    examiner must show: {'; '.join(g['examiner_must_show'])}"
                  f"\n    schemes: {', '.join(g['schemes'])}")
    if info.get("schemes"):
        print("\nSchemes")
        for name, s in info["schemes"].items():
            print(f"{name}\n    {s['description']}")
            for slot in s.get("premises", []):
                print(f"    premise: {json.dumps(slot)}")
            for slot in s.get("side_premises", []):
                print(f"    side premise: {json.dumps(slot)}")
    return 0


def _cmd_query(args) -> int:
    doc = load_document(args.file)
    try:
        if args.what == "work-queue":
            result = reliance.work_queue(doc)
        elif args.id is None:
            print(f"query {args.what} needs an id", file=sys.stderr)
            return 2
        elif args.what == "status":
            result = reliance.standing(doc, args.id)
        elif args.what == "basis":
            result = reliance.basis(doc, args.id)
        else:
            result = reliance.errata(doc, args.id)
    except KeyError as e:
        print(e.args[0], file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    if args.what == "work-queue":
        if not result:
            print("nothing left: the document is closed at file level")
        for item in result:
            label = item["kind"] if item["kind"] == "document" else f"{item['kind']} {item['id']}"
            print(label)
            for r in item["reasons"]:
                print(f"    {r['code']}: {r['message']}")
    elif args.what == "status":
        print(f"{result['sentence']}: own {result['own'] or 'nothing to check'}, "
              f"inherited {result['inherited'] or 'nothing to check'}")
        if result["held_back_by"]:
            print(f"    held back by: {', '.join(result['held_back_by'])}")
    elif args.what == "basis":
        for n, s in enumerate(result["sets"], 1):
            print(f"line {n}: {', '.join(s) or '(rests on nothing)'}")
        if result["truncated"]:
            print("(truncated: more lines of argument exist)")
    else:
        print(f"if source {result['source']} fails ({len(result['links'])} link(s)):")
        print(f"    fall: {', '.join(result['fall']) or '(none)'}")
        print(f"    weakened, another line remains: {', '.join(result['weakened']) or '(none)'}")
        if result["uncertain"]:
            print(f"    uncertain: {', '.join(result['uncertain'])}")
    return 0


def build_resolvers(texts: str | None, courtlistener: bool) -> list:
    """Case law first (it can also use supplied opinion text), then plain text for everything else."""
    text = TextResolver(texts) if texts else None
    resolvers = []
    if courtlistener:
        resolvers.append(CaseLawResolver(CourtListenerClient(), texts=text))
    if text:
        resolvers.append(text)
    return resolvers


def _cmd_resolve(args) -> int:
    resolvers = build_resolvers(args.texts, args.courtlistener)
    if not resolvers:
        print("nothing to do: give --texts DIR and/or --courtlistener", file=sys.stderr)
        return 2
    doc, results = run_resolvers(load_document(args.file), resolvers, recheck=args.recheck)
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for r in results:
            where = f"{r['sentence']}#{r['index']} ({r['source']})"
            if "skipped" in r:
                print(f"skipped    {where}: {r['skipped']}")
                continue
            checks = ", ".join(f"{k} {v}" for k, v in r["checks"].items() if v != "na")
            print(f"{r['after']:10} {where}: {checks}")
            if r.get("note"):
                print(f"           {r['note']}")
    target = args.file if args.in_place else args.output
    if target:
        save_document(doc, target)
        print(f"\nwrote {target}", file=sys.stderr)
    elif not args.json:
        print("\n(dry run: nothing written; use -o FILE or --in-place)", file=sys.stderr)
    return 1 if any(r.get("after") == "failed" for r in results) else 0


def _cmd_migrate(args) -> int:
    doc = migrate(load_document(args.file))
    if args.output:
        save_document(doc, args.output)
    else:
        print(json.dumps(doc, indent=2, ensure_ascii=False))
    return 0


def _cmd_schema(args) -> int:
    print(json.dumps(document_schema(), indent=2))
    return 0


def _cmd_oa_review(args) -> int:
    from .patentprosecution.officeaction import review_cli  # imported only when used
    return review_cli.run(args)


def _add_oa(sub) -> None:
    """``lexpile oa review``: review a reply written by someone else against the record (lane REVIEW)."""
    oa = sub.add_parser("oa", help="office action tools (patent prosecution)")
    oasub = oa.add_subparsers(dest="oa_cmd", required=True)
    r = oasub.add_parser("review", help="review a reply written by someone else against the record")
    r.add_argument("matter", help="the matter JSON (the record)")
    r.add_argument("reply", help="the reply: .txt, .md, .pdf or .docx")
    r.add_argument("--cache", metavar="VERDICTS.json", help="the judge's verdict cache")
    r.add_argument("--reader-cache", metavar="FILE", help="the reader's section readings (JSON)")
    r.add_argument("--no-model", action="store_true", help="call no model; list what would have been asked")
    r.add_argument("--max-calls", type=int, metavar="N", help="required for a live run: the most model calls")
    r.add_argument("--house-rules", action="store_true", help="also show the house-rule flags")
    r.add_argument("--json", metavar="OUT", help="write the review and its certificate as JSON")
    r.add_argument("--report", metavar="OUT", help="write the text report")
    r.add_argument("--judge-model", help="judge model (default the library's)")
    r.add_argument("--reader-model", help="reader model (default the library's)")
    r.add_argument("--bound", type=int, default=2, help="record look-ups the judge may make per question")
    r.set_defaults(fn=_cmd_oa_review)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="lexpile", description="Typed-sentence documents for rigorous writing.")
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="check a document against its pack")
    v.add_argument("file")
    v.add_argument("--level", choices=LEVELS, default="draft")
    v.add_argument("--json", action="store_true")
    v.set_defaults(fn=_cmd_validate)

    r = sub.add_parser("render", help="render a document to Markdown")
    r.add_argument("file")
    r.add_argument("--mode", choices=("filing", "audit", "record"), default="filing")
    r.add_argument("--level", choices=LEVELS, default="review", help="check level shown in the audit")
    r.add_argument("--force", action="store_true", help="render a filing even with structural errors")
    r.add_argument("-o", "--output")
    r.set_defaults(fn=_cmd_render)

    t = sub.add_parser("types", help="list a pack's sentence types and rules")
    t.add_argument("--pack", default="us-patent-prosecution")
    t.add_argument("--json", action="store_true")
    t.set_defaults(fn=_cmd_types)

    q = sub.add_parser("query", help="ask what a sentence rests on, how firm it is, or what to do next")
    q.add_argument("what", choices=("work-queue", "status", "basis", "errata"))
    q.add_argument("file")
    q.add_argument("id", nargs="?", help="sentence id (status, basis) or source id (errata)")
    q.add_argument("--json", action="store_true")
    q.set_defaults(fn=_cmd_query)

    rs = sub.add_parser("resolve", help="run the mechanical checks on support links")
    rs.add_argument("file")
    rs.add_argument("--texts", metavar="DIR", help="folder of plain-text sources, one <source id>.txt each")
    rs.add_argument("--courtlistener", action="store_true",
                    help="look up case citations on CourtListener (token in COURTLISTENER_API_TOKEN)")
    rs.add_argument("--recheck", action="store_true", help="also re-run checks on links already judged")
    rs.add_argument("-o", "--output")
    rs.add_argument("--in-place", action="store_true")
    rs.add_argument("--json", action="store_true")
    rs.set_defaults(fn=_cmd_resolve)

    m = sub.add_parser("migrate", help="upgrade a v0.1 or v0.2 document to the current format")
    m.add_argument("file")
    m.add_argument("-o", "--output")
    m.set_defaults(fn=_cmd_migrate)

    s = sub.add_parser("schema", help="print the document JSON Schema")
    s.set_defaults(fn=_cmd_schema)

    _add_oa(sub)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
