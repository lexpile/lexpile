"""Check a pack's coverage ledger against the pack and write the readable report.

Run: python tools/coverage_report.py <repo root> [pack id]
The ledger (coverage/<pack>.json) records which real documents have been read, how each move in
them maps to the pack, and which situations are still only candidates. See its how_to_extend.
"""
import json
import sys
from collections import Counter
from pathlib import Path

FITS = ("exact", "loose", "none")
STATUSES = ("built", "proposed", "out of scope")


def problems(ledger, pack) -> list[str]:
    out = []
    known = set(pack.schemes) | set(pack.types)
    for ex in ledger["examples"]:
        for m in ex["moves"]:
            where = f"{ex['id']}: {m['move'][:40]!r}"
            if m["fit"] not in FITS:
                out.append(f"{where}: fit must be one of {FITS}")
            if m["maps_to"] is not None and m["maps_to"] not in known:
                out.append(f"{where}: maps_to {m['maps_to']!r} is not a scheme or type of {pack.ref}")
            if m["ground"] is not None and m["ground"] not in pack.grounds:
                out.append(f"{where}: ground {m['ground']!r} is not in {pack.ref}")
            if (m["maps_to"] is None) != (m["fit"] == "none"):
                out.append(f"{where}: fit 'none' and a null maps_to go together")
            if m["fit"] != "exact" and not m.get("note") and m["maps_to"] not in ("procedural",):
                out.append(f"{where}: a loose or missing fit needs a note")
    for c in ledger["candidates"]:
        if c["status"] not in STATUSES:
            out.append(f"candidate {c['id']}: status must be one of {STATUSES}")
    return out


def stats(ledger, pack) -> dict:
    moves = [m for ex in ledger["examples"] for m in ex["moves"]]
    fit = Counter(m["fit"] for m in moves)
    seen = {m["maps_to"] for m in moves}
    return {"examples": len(ledger["examples"]), "moves": len(moves), **{f: fit.get(f, 0) for f in FITS},
            "schemes_seen": sorted(s for s in pack.schemes if s in seen),
            "schemes_never_seen": sorted(s for s in pack.schemes if s not in seen and s != "default")}


def report(ledger, pack) -> str:
    st = stats(ledger, pack)
    L = [f"# Coverage of the `{pack.id}` pack\n",
         f"Generated from `coverage/{pack.id}.json` against {pack.ref}. Ledger last updated {ledger['updated']}.\n",
         f"**Question ({ledger['status']}).** {ledger['question']}\n",
         f"**Where it stands.** {st['examples']} sources read, {st['moves']} moves recorded: {st['exact']} fit a scheme or type exactly, "
         f"{st['loose']} loosely, {st['none']} not at all. {len(st['schemes_seen'])} of {len(st['schemes_seen']) + len(st['schemes_never_seen'])} "
         f"schemes have been seen in a real or example response; the other {len(st['schemes_never_seen'])} come from the MPEP and PatentAssist only.\n",
         f"**How far to trust this.** {ledger['sampling_notes']}\n",
         "## How to extend\n"]
    L += [f"{n}. {step}" for n, step in enumerate(ledger["how_to_extend"], 1)]
    L.append("\n## Gaps found in examples\n")
    gaps = [(ex, m) for ex in ledger["examples"] for m in ex["moves"] if m["fit"] == "none"]
    L += [f"- **{m['move']}** ({ex['id']}). {m.get('note', '')}" for ex, m in gaps] or ["None."]
    L.append("\n## Candidate situations\n")
    L.append("| Candidate | Authority | Status | Note |\n| --- | --- | --- | --- |")
    for c in ledger["candidates"]:
        note = c.get("note", "") or (f"Checked: {c['verified']}" if c.get("verified") else "")
        L.append(f"| {c['title']} | {c.get('authority', '')} | {c['status']} | {note} |")
    L.append("\n## Schemes not yet seen in any example\n")
    L.append(", ".join(f"`{s}`" for s in st["schemes_never_seen"]) or "None.")
    L.append("\n## Examples read\n")
    for ex in ledger["examples"]:
        L.append(f"### {ex['source']}\n\n{ex['kind']}. Read: {ex['read']}. <{ex['url']}>\n")
        L.append("| Move | Situation | Maps to | Fit | Note |\n| --- | --- | --- | --- | --- |")
        for m in ex["moves"]:
            L.append(f"| {m['move']} | {m['ground'] or ''} | {('`' + m['maps_to'] + '`') if m['maps_to'] else ''} | {m['fit']} | {m.get('note', '')} |")
        L.append("")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    root = Path(sys.argv[1])
    sys.path.insert(0, str(root / "src"))
    from lexpile.packs import load_pack
    pid = sys.argv[2] if len(sys.argv) > 2 else "us-patent-prosecution"
    ledger = json.loads((root / "coverage" / f"{pid}.json").read_text("utf-8"))
    pack = load_pack(ledger["pack"])
    bad = problems(ledger, pack)
    if bad:
        sys.exit("ledger problems:\n  " + "\n  ".join(bad))
    name = "PATENT-COVERAGE.md" if pid == "us-patent-prosecution" else f"COVERAGE-{pid}.md"
    (root / name).write_text(report(ledger, pack), "utf-8", newline="\n")
    st = stats(ledger, pack)
    print(f"{st['moves']} moves: {st['exact']} exact, {st['loose']} loose, {st['none']} none; {len(st['schemes_never_seen'])} schemes never seen")
