"""The figure index: for the application and each reference, figure label -> drawing sheet image(s).

What it records, per figure ("Fig. 12"):

- ``sheets``    the sheet image(s) the figure is on, copied next to matter.json (``figures/<doc>/...``), each
                with its sha256 and the file it was copied from;
- ``map_by``    who said which figure is on which sheet: the pipeline pack's ``drw/INDEX.md`` (its sheet map,
                built from the original PDF's text layer by cp/pack_to_b.py) or, for a sheet the INDEX leaves
                empty, a model asked "which figure labels appear on this sheet?" (once per sheet, cached by the
                image's sha256, recorded as read by that model);
- ``numerals``  reference numerals the TEXT associates with the figure, where it says so: a narrow reader
                question per figure over the passages that name it, every answer held by code to those passages
                (the numeral and its name must appear in the passage the reader gives), ``read_by`` recorded.

Which passages "name" a figure is found by code from the figure-label format ("FIG. 12", "FIGS. 11 and 12",
"FIGS. 4A-4C"), the same mechanical citation format ``Reference.resolve`` reads; nothing else in the prose is
read by code. Nothing is guessed: a sheet with no label in the INDEX and no reader stays unassigned and is
listed in ``unassigned``.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Callable

from ..model import figure_key, normalize
from .pack import sha256

SHEET_READS = "sheet_reads.json"  # cache of image reads, keyed by the sheet's sha256, beside the copied sheets
_INDEX_LINE = re.compile(r"^##\s+(.+?)\s+\((\d+) sheets?\):\s*sheet\s*->\s*figures\s*(\{.*\})\s*$")
_FIG_SPAN = re.compile(r"\bFIG(?:URE)?S?\.?\s*((?:\d{1,3}[A-Z]?(?:\s*(?:,|and|or|-|–|through|to)\s*)?)+)", re.I)


def read_index(drw: Path) -> dict[str, dict[int, list[str]]]:
    """The pack's sheet map (``drw/INDEX.md``): folder name -> {sheet number: [figure labels]}; {} if absent."""
    f = drw / "INDEX.md"
    out: dict[str, dict[int, list[str]]] = {}
    if not f.is_file():
        return out
    for line in f.read_text(encoding="utf-8").splitlines():
        m = _INDEX_LINE.match(line.strip())
        if m:
            out[m[1]] = {int(k): [str(x) for x in v] for k, v in json.loads(m[3]).items()}
    return out


def labels_in(text: str) -> list[str]:
    """Figure keys a passage names in the figure-label format: "FIGS. 4A-4C and 5" -> Fig. 4A, 4B, 4C, Fig. 5."""
    out: list[str] = []
    for m in _FIG_SPAN.finditer(text or ""):
        toks = re.findall(r"\d{1,3}[A-Z]?|-|–|through|to", m[1], re.I)
        prev = None
        i = 0
        while i < len(toks):
            t = toks[i]
            if t.lower() in ("-", "–", "through", "to") and prev and i + 1 < len(toks):
                a, b = re.fullmatch(r"(\d+)([A-Z]?)", prev, re.I), re.fullmatch(r"(\d+)([A-Z]?)", toks[i + 1], re.I)
                if a and b and a[2] and b[2] and a[1] == b[1]:  # 4A-4C
                    for c in range(ord(a[2].upper()) + 1, ord(b[2].upper()) + 1):
                        out.append(f"Fig. {a[1]}{chr(c)}")
                elif a and b and not a[2] and not b[2] and int(b[1]) - int(a[1]) < 30:  # 11-13
                    out += [f"Fig. {n}" for n in range(int(a[1]) + 1, int(b[1]) + 1)]
                prev = toks[i + 1]
                i += 2
                continue
            if re.fullmatch(r"\d{1,3}[A-Z]?", t, re.I):
                out.append(figure_key(t))
                prev = t
            i += 1
    return list(dict.fromkeys(out))


def naming_passages(passages: dict[str, str], key: str, limit: int = 8) -> list[tuple[str, str]]:
    """The passages that name figure ``key`` (or the bare figure a lettered view belongs to)."""
    base = re.sub(r"[A-Z]$", "", key)
    return [(k, v) for k, v in passages.items() if key in labels_in(v) or (base != key and base in labels_in(v))][:limit]


NUMERALS_PROMPT = """List the reference numerals that the TEXT says are shown in {fig}, or describes while discussing {fig}.
Give only numerals the TEXT ties to {fig}; give each numeral's name as the TEXT writes it and the passage key it is in.

TEXT:
{text}

Answer with JSON only: {{"items": [{{"numeral": "180", "name": "support member", "where": "[0125]"}}]}} (an empty list if none)."""


def read_numerals(reader: Callable[[str], list], fig: str, shown: list[tuple[str, str]]) -> tuple[list[dict], list[str]]:
    """One narrow reader question for one figure; every answer held to the passages shown. (kept, dropped)."""
    text = "\n".join(f"[{k}] {v[:900]}" for k, v in shown)
    items = reader(NUMERALS_PROMPT.format(fig=fig.replace("Fig.", "FIG."), text=text))
    pool = dict(shown)
    kept, dropped = [], []
    for it in items or []:
        num, name, where = str(it.get("numeral", "")).strip(), str(it.get("name", "")).strip(), str(it.get("where", "")).strip()
        src = pool.get(where) or pool.get(f"[{where.strip('[]')}]")
        if not num or src is None:
            dropped.append(f"{fig} {num!r}: the passage {where!r} was not shown")
        elif not re.search(rf"(?<![\w.]){re.escape(num)}(?![\w])", src):
            dropped.append(f"{fig} {num!r}: not in {where}")
        elif name and normalize(name) not in normalize(src):
            dropped.append(f"{fig} {num!r}: the name {name!r} is not in {where}")
        else:
            kept.append({"numeral": num, "name": name, "where": where if where in pool else f"[{where.strip('[]')}]"})
    seen, uniq = set(), []
    for k in kept:
        if k["numeral"] not in seen:
            seen.add(k["numeral"])
            uniq.append(k)
    return uniq, dropped


def index_document(sheets_dir: Path, folder: str, sheet_map: dict[int, list[str]], out_dir: Path, slug: str, *,
                   passages: dict[str, str] | None = None, want: set[str] | None = None,
                   sheet_reader: Callable | None = None, sheet_reader_name: str = "",
                   numeral_reader: Callable | None = None, numeral_reader_name: str = "",
                   cache: dict | None = None, notes: list | None = None) -> dict:
    """The figure index of one document. ``want``: the figure keys whose numerals are read (None: all)."""
    notes = notes if notes is not None else []
    cache = cache if cache is not None else {}
    files = sorted((sheets_dir / folder).glob("*.png"),
                   key=lambda f: int(m[1]) if (m := re.search(r"SHEET_(\d+)", f.name)) else 0)
    dest = out_dir / "figures" / slug
    dest.mkdir(parents=True, exist_ok=True)
    index: dict[str, dict] = {}
    unassigned: list[int] = []
    for f in files:
        m = re.search(r"SHEET_(\d+)", f.name)
        n = int(m[1]) if m else None
        target = dest / f.name
        if not target.exists() or sha256(target) != sha256(f):
            shutil.copyfile(f, target)
        digest = sha256(target)
        sheet = {"sheet": n, "file": str(target.relative_to(out_dir)).replace("\\", "/"), "sha256": digest,
                 "source": str(f)}
        labels, by = list(sheet_map.get(n, [])) if n is not None else [], "pipeline pack drw/INDEX.md (text layer " \
                                                                            "of the original PDF, cp/pack_to_b.py)"
        if not labels and sheet_reader is not None:
            hit = cache.get(digest)
            if hit is None:
                got = sheet_reader(str(target))
                hit = {"labels": [str(x) for x in got], "read_by": sheet_reader_name or "model sheet reader"}
                cache[digest] = hit
            labels, by = hit["labels"], f"model: {hit['read_by']} (image question, cached by sha256)"
        if not labels:
            unassigned.append(n)
            continue
        for lab in labels:
            key = figure_key(lab)
            e = index.setdefault(key, {"sheets": [], "map_by": by})
            e["sheets"].append(sheet)
            if by not in e["map_by"]:
                e["map_by"] += f"; {by}"
    for key, e in index.items():
        if passages is None or (want is not None and key not in want):
            continue
        shown = naming_passages(passages, key)
        brief = [k for k, v in shown if re.match(rf"\s*FIG(?:URE)?\.?\s*{re.escape(key[5:])}\s+(?:is|shows|illustrates|depicts)\b",
                                                  v, re.I)]
        if not shown or (numeral_reader is None):
            e["numerals"], e["numerals_read_by"] = [], ("no passage names this figure" if not shown else "not read")
            continue
        if len(shown) == len(brief) and all(len(v) < 400 for k, v in shown):
            e["numerals"], e["numerals_read_by"] = [], "only the brief description names this figure; not read"
            continue
        kept, dropped = read_numerals(numeral_reader, key, shown)
        e["numerals"] = kept
        e["numerals_read_by"] = f"{numeral_reader_name or 'reader'}; held by code to {[k for k, _ in shown]}"
        notes += dropped
    out = dict(sorted(index.items(), key=lambda kv: _order(kv[0])))
    if unassigned:
        notes.append(f"{slug}: sheets {unassigned} carry no figure label in the INDEX and were not read")
    return {"index": out, "unassigned": unassigned, "sheets": len(files)}


def _order(key: str):
    m = re.fullmatch(r"Fig\. (\d+)([A-Z]?)", key)
    return (int(m[1]), m[2]) if m else (10 ** 6, key)


def mapped_figures(matter: dict) -> dict[str, set[str]]:
    """Reference id -> figure keys the examiner's mappings cite (whose numerals are worth reading)."""
    out: dict[str, set[str]] = {}
    for rj in matter.get("rejections", []):
        for mp in rj.get("mappings", []):
            wheres = [f.get("where", "") for f in mp.get("features", [])] + [mp.get("where", "")]
            for w in wheres:
                out.setdefault(mp["reference"], set()).update(labels_in(w or ""))
    return out


def add_figure_index(matter: dict, run: str | Path, out_dir: str | Path, *, sheet_reader: Callable | None = None,
                     sheet_reader_name: str = "", numeral_reader: Callable | None = None,
                     numeral_reader_name: str = "", read_all_numerals: bool = False,
                     read_spec_sheets: bool = False) -> list[str]:
    """Write ``figures`` (label -> sheets, numerals) on the spec and each reference of a matter dict, copying the
    sheets into ``out_dir/figures``. Only the figure keys are touched; returns notes for the caveats.
    The application's unlabeled sheets are image-read only with ``read_spec_sheets`` (no mapping cites them)."""
    run, out_dir = Path(run), Path(out_dir)
    drw = run / "01-pack" / "matter" / "record" / "drw"
    if not drw.is_dir():
        drw = run / "matter" / "record" / "drw"
    notes: list[str] = []
    if not drw.is_dir():
        return [f"FIGURES: no drw folder in {run}; no figure index"]
    smap = read_index(drw)
    cache_f = out_dir / "figures" / SHEET_READS
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.is_file() else {}
    want = mapped_figures(matter)
    base = out_dir

    def passages_of(d: dict) -> dict:
        p = dict(d.get("passages") or {})
        return p

    docs = [(r, r["short"]) for r in matter.get("references", []) if r.get("kind") == "prior_art"]
    for r, folder in docs:
        if not (drw / folder).is_dir() or not list((drw / folder).glob("*.png")):
            r["figures"] = {}
            notes.append(f"FIGURES: {folder}: no drawing sheets in the pack; its figures cannot be shown to a judge")
            continue
        got = index_document(drw, folder, smap.get(folder, {}), base, r["id"], passages=passages_of(r),
                             want=None if read_all_numerals else want.get(r["id"], set()),
                             sheet_reader=sheet_reader, sheet_reader_name=sheet_reader_name,
                             numeral_reader=numeral_reader, numeral_reader_name=numeral_reader_name,
                             cache=cache, notes=notes)
        r["figures"] = got["index"]
        r["figure_sheets"] = got["sheets"]
    spec = matter.get("spec") or {}
    if (drw / "application").is_dir():
        got = index_document(drw, "application", smap.get("application", {}), base, "application",
                             passages=passages_of(spec), want=None if read_all_numerals else set(),
                             sheet_reader=sheet_reader if read_spec_sheets else None,
                             sheet_reader_name=sheet_reader_name, numeral_reader=numeral_reader,
                             numeral_reader_name=numeral_reader_name, cache=cache, notes=notes)
        spec["figures"] = got["index"]
        spec["figure_sheets"] = got["sheets"]
    if cache:
        cache_f.parent.mkdir(parents=True, exist_ok=True)
        cache_f.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    return notes


def main(argv=None) -> int:
    """python -m lexpile.patentprosecution.officeaction.load.figures <run dir> <example dir> [--live]: add the figure index to an existing
    matter.json in place (only the figure keys change)."""
    import argparse
    ap = argparse.ArgumentParser(prog="python -m lexpile.patentprosecution.officeaction.load.figures")
    ap.add_argument("run")
    ap.add_argument("out")
    ap.add_argument("--live", action="store_true", help="read numerals (and unlabeled reference sheets) with models")
    ap.add_argument("--spec-sheets", action="store_true", help="also image-read the application's unlabeled sheets")
    a = ap.parse_args(argv)
    out = Path(a.out)
    mf = out / "matter.json"
    matter = json.loads(mf.read_text(encoding="utf-8"))
    kw = {}
    if a.live:
        from .. import adapters as ad
        nr = ad.claude_reader(ad.DEFAULT_MODELS["judge"], fields=("numeral", "where"), allow_empty=True,
                              role="figure-numerals", system="You list what a patent's text says, as instructed. "
                                                             "Return only the JSON.")
        sr = ad.claude_sheet_reader()
        kw = dict(numeral_reader=nr, numeral_reader_name=f"{ad.DEFAULT_MODELS['judge']} figure-numerals/0.1",
                  sheet_reader=sr, sheet_reader_name=sr.name, read_spec_sheets=a.spec_sheets)
    notes = add_figure_index(matter, a.run, out, **kw)
    matter.setdefault("source", {})["figures"] = {
        "from": str(Path(a.run) / "01-pack" / "matter" / "record" / "drw"), "loader": "lexpile.patentprosecution.officeaction.load.figures",
        "notes": notes}
    mf.write_text(json.dumps(matter, indent=1, ensure_ascii=False), encoding="utf-8")
    for d in [matter.get("spec", {})] + matter.get("references", []):
        if isinstance(d.get("figures"), dict):
            print(f"{d.get('short') or d.get('id')}: {len(d['figures'])} figure(s) on {d.get('figure_sheets', 0)} "
                  f"sheet(s); numerals read for {sum(1 for e in d['figures'].values() if e.get('numerals'))}")
    for n in notes:
        print("  -", n)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
