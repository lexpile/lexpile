"""The sheet inventory (lane FIG2): what is printed on a drawing sheet, read once per sheet and cached by sha256.

For each sheet, two independent image reads (by default Sonnet and Opus, ``adapters.claude_inventory_reader``) are
asked one narrow question: the sheet's orientation (the clockwise rotation that puts its FIG. labels upright), the
figure labels on it, and every reference numeral printed in each figure, as printed (lead-lined or arrowed). Code
combines the two reads:

- a numeral is PRESENT in a figure when both reads list it there; UNCERTAIN when only one does (or when a read could
  not assign it to one figure of a sheet that holds several); ABSENT when neither read lists it anywhere it could
  belong to that figure;
- the orientation is used when both reads give the same rotation; otherwise the sheet is shown as scanned and the
  disagreement is recorded;
- every disagreement (labels, numerals, orientation) is listed.

The result is stored on each sheet of the example's figure index (``sheet["inventory"]``, with ``read_by``), and an
upright copy of a rotated sheet is written beside it (``sheet["upright"]``: file, sha256, rotation; grayscale PNG,
written by the small decoder below: the package has no image library). Presence of a numeral in a figure is then a
LOOKUP in code (``presence``), counted in its own allowance class ``sheet-inventory`` at an assumed rate.

    python -m lexpile.patentprosecution.officeaction.load.inventory <example dir> [--live] [--all] [--docs strempke,vladimirova]

Without ``--live`` only the cache is used. By default only the sheets of the figures the examiner's mappings cite are
read (``load.figures.mapped_figures``); ``--all`` reads every sheet.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import zlib
from pathlib import Path
from typing import Callable

from ..model import figure_key

INVENTORY_VERSION = "sheet-inventory/0.1"
INVENTORY_CACHE = "sheet_inventory.json"  # beside the copied sheets: sha256 -> {reader name -> read}

INVENTORY_PROMPT = """This image is one drawing sheet of a patent. Report what is printed on it, exactly as printed.

1. "orientation": the number of degrees the sheet must be rotated CLOCKWISE so that its "FIG." labels read upright:
   0, 90, 180 or 270.
2. "figures": for each figure label printed on the sheet (such as "FIG. 12" or "FIG. 4A"), the reference numerals
   printed in that figure: the numbers (with any letter suffix, such as 24a or 152') that name parts by a lead line,
   an arrow or placement. List each numeral once per figure, however often it is printed.
   Do not list figure numbers, the sheet number (such as "4/24"), page or patent numbers, or numbers in a legend
   table or flow-chart box text unless they are reference numerals.
3. "unattributed": numerals printed on the sheet that you cannot assign to one figure.

Answer with JSON only:
{"orientation": 0, "figures": [{"label": "12", "numerals": ["20", "152"]}], "unattributed": []}"""

_NUM = re.compile(r"^\d{1,4}[A-Za-z]?'{0,2}$")


def _numeral(x) -> str | None:
    s = str(x).strip().replace("’", "'").replace("′", "'")
    return s if _NUM.match(s) else None


def parse_inventory(v) -> dict:
    """One read, held to the form: orientation in (0, 90, 180, 270); labels as figure keys; numerals as printed
    tokens (digits, an optional letter, optional primes). Anything else raises ValueError (the adapter retries once)."""
    if not isinstance(v, dict):
        raise ValueError("the answer is not a JSON object")
    try:
        orient = int(v.get("orientation", 0)) % 360
    except (TypeError, ValueError):
        raise ValueError('"orientation" is not a number')
    if orient not in (0, 90, 180, 270):
        raise ValueError('"orientation" must be 0, 90, 180 or 270')
    figs = v.get("figures")
    if not isinstance(figs, list):
        raise ValueError('"figures" is not a list')
    out: dict[str, list[str]] = {}
    for f in figs:
        if not isinstance(f, dict) or "label" not in f or not isinstance(f.get("numerals", []), list):
            raise ValueError('each figure needs "label" and a "numerals" list')
        lab = str(f["label"]).upper().replace("FIGURE", "").replace("FIG.", "").replace("FIG", "").strip()
        key = figure_key(lab)
        if not key.startswith("Fig. "):
            raise ValueError(f"figure label {f['label']!r} is not a figure label")
        nums = out.setdefault(key, [])
        for n in f.get("numerals", []):
            t = _numeral(n)
            if t and t not in nums:
                nums.append(t)
    un = [t for t in (_numeral(x) for x in (v.get("unattributed") or [])) if t]
    return {"orientation": orient, "figures": out, "unattributed": list(dict.fromkeys(un))}


def combine(reads: list[dict], names: list[str]) -> dict:
    """Two (or more) reads of one sheet -> the inventory. Present: every read lists it in that figure; uncertain:
    some read does (or some read left it unattributed on a sheet of several figures); the rest is absent."""
    labels = [set(r["figures"]) for r in reads]
    agreed = sorted(set.intersection(*labels), key=_order) if labels else []
    every = sorted(set.union(*labels), key=_order) if labels else []
    disagree = []
    if set(every) != set(agreed):
        disagree.append("figure labels: " + " / ".join(", ".join(sorted(x, key=_order)) or "none" for x in labels))
    figures = {}
    for k in every:
        sets = [set(r["figures"].get(k, [])) | (set(r["unattributed"]) if len(r["figures"]) <= 1 else set())
                for r in reads]
        unattr = set().union(*[set(r["unattributed"]) for r in reads]) if len(every) > 1 else set()
        present = set.intersection(*sets)
        some = set.union(*sets) | unattr
        figures[k] = {"present": sorted(present, key=_numkey), "uncertain": sorted(some - present, key=_numkey),
                      "read_by_all": k in agreed}
        if some - present:
            disagree.append(f"{k}: only one read lists {', '.join(sorted(some - present, key=_numkey))}")
    sheet_sets = [set(n for v in r["figures"].values() for n in v) | set(r["unattributed"]) for r in reads]
    orients = [r["orientation"] for r in reads]
    orientation = orients[0] if orients and len(set(orients)) == 1 else None
    if orientation is None and orients:
        disagree.append("orientation: " + " / ".join(str(o) for o in orients) + " (shown as scanned)")
    return {"version": INVENTORY_VERSION, "read_by": list(names), "labels": agreed, "labels_any": every,
            "figures": figures,
            "sheet": {"present": sorted(set.intersection(*sheet_sets), key=_numkey) if sheet_sets else [],
                      "uncertain": sorted(set.union(*sheet_sets) - set.intersection(*sheet_sets), key=_numkey)
                      if sheet_sets else []},
            "orientation": orientation, "orientation_reads": orients, "disagreements": disagree,
            "reads": [{"by": n, **r} for n, r in zip(names, reads)]}


def _order(key: str):
    m = re.fullmatch(r"Fig\. (\d+)([A-Z]?)", key)
    return (int(m[1]), m[2]) if m else (10 ** 6, key)


def _numkey(n: str):
    m = re.match(r"(\d+)(.*)", n)
    return (int(m[1]), m[2]) if m else (10 ** 9, n)


# ------------------------------------------------------------------ presence: a lookup in code
def presence(sheets: list[dict], figure: str, numeral: str) -> str | None:
    """Is ``numeral`` printed in ``figure``, per the inventory of the figure's sheet(s)? "present" | "uncertain" |
    "absent", or None when a sheet has no inventory (nothing to look up). A figure on several sheets: present if
    present on any; absent only if absent on every one."""
    figure, numeral = figure_key(figure), str(numeral).strip()
    states = []
    for s in sheets:
        inv = s.get("inventory")
        if not inv:
            return None
        ent = (inv.get("figures") or {}).get(figure)
        if ent is None:
            # the reads did not name this figure on the sheet: a single-figure sheet (by the index) is read whole
            single = len(inv.get("labels_any") or []) <= 1
            if single:
                ent = inv.get("sheet") or {}
            else:
                states.append("uncertain" if numeral in (inv.get("sheet") or {}).get("present", []) +
                              (inv.get("sheet") or {}).get("uncertain", []) else "absent")
                continue
        if numeral in ent.get("present", []):
            states.append("present")
        elif numeral in ent.get("uncertain", []):
            states.append("uncertain")
        else:
            states.append("absent")
    if not states:
        return None
    if "present" in states:
        return "present"
    if "uncertain" in states:
        return "uncertain"
    return "absent"


# ------------------------------------------------------------------ upright copies (no image library)
def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else (b if pb <= pc else c)


def read_png_gray(path: str | Path) -> tuple[int, int, bytes]:
    """A PNG as 8-bit grayscale (width, height, w*h bytes). Bit depths 1, 2, 4, 8 gray; 8-bit RGB, RGBA and
    gray+alpha (the green channel stands for gray: drawings are black and white). Not interlaced."""
    raw = Path(path).read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, ihdr = 8, [], None
    while pos < len(raw):
        n, typ = struct.unpack(">I4s", raw[pos:pos + 8])
        body = raw[pos + 8:pos + 8 + n]
        if typ == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", body)
        elif typ == b"IDAT":
            idat.append(body)
        elif typ == b"IEND":
            break
        pos += 12 + n
    w, h, bd, ct, _, _, il = ihdr
    if il:
        raise ValueError("interlaced PNG not supported")
    chans = {0: 1, 2: 3, 4: 2, 6: 4}.get(ct)
    if chans is None or (ct != 0 and bd != 8) or bd not in (1, 2, 4, 8):
        raise ValueError(f"PNG colour type {ct} depth {bd} not supported")
    bpp = max(1, chans * bd // 8)
    stride = (w * chans * bd + 7) // 8
    data = zlib.decompress(b"".join(idat))
    prev = bytearray(stride)
    rows = []
    i = 0
    for _ in range(h):
        f = data[i]
        line = bytearray(data[i + 1:i + 1 + stride])
        i += 1 + stride
        if f == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                line[x] = (line[x] + ((line[x - bpp] if x >= bpp else 0) + prev[x]) // 2) & 255
        elif f == 4:
            for x in range(stride):
                line[x] = (line[x] + _paeth(line[x - bpp] if x >= bpp else 0, prev[x],
                                            prev[x - bpp] if x >= bpp else 0)) & 255
        prev = line
        rows.append(bytes(line))
    if ct == 0 and bd < 8:
        per = 8 // bd
        mask = (1 << bd) - 1
        scale = 255 // mask
        table = [bytes(((b >> (8 - bd * (k + 1))) & mask) * scale for k in range(per)) for b in range(256)]
        out = b"".join(b"".join(table[b] for b in r)[:w] for r in rows)
    elif ct == 0:
        out = b"".join(rows)
    else:
        g = 1 if ct in (2, 6) else 0  # green channel of RGB(A); gray of gray+alpha
        out = b"".join(r[g::chans] for r in rows)
    return w, h, out


def rotate_gray(w: int, h: int, px: bytes, degrees: int) -> tuple[int, int, bytes]:
    """Rotate a w*h grayscale image clockwise by 0, 90, 180 or 270 degrees (by slicing, no per-pixel loop)."""
    d = degrees % 360
    if d == 0:
        return w, h, px
    if d == 180:
        return w, h, px[::-1]
    if d == 90:  # new row y' = old column y', read bottom to top
        return h, w, b"".join(px[x::w][::-1] for x in range(w))
    if d == 270:  # new row y' = old column w-1-y', top to bottom
        return h, w, b"".join(px[w - 1 - y::w] for y in range(w))
    raise ValueError("rotation must be 0, 90, 180 or 270")


def write_png_gray(path: str | Path, w: int, h: int, px: bytes) -> str:
    """Write an 8-bit grayscale PNG; returns its sha256."""
    raw = b"".join(b"\x00" + px[y * w:(y + 1) * w] for y in range(h))

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xFFFFFFFF)
    blob = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))
    Path(path).write_bytes(blob)
    return hashlib.sha256(blob).hexdigest()


def upright_copy(src: Path, rotation: int, dest_dir: Path) -> dict:
    """An upright copy of a sheet: {"file" (name), "sha256", "rotation", "how"}."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = dest_dir / f"{src.stem}.upright{rotation}.png"
    w, h, px = read_png_gray(src)
    w2, h2, px2 = rotate_gray(w, h, px, rotation)
    digest = write_png_gray(out, w2, h2, px2)
    return {"file": out.name, "sha256": digest, "rotation": rotation,
            "how": f"rotated {rotation} degrees clockwise (both inventory reads agreed); 8-bit grayscale copy"}


# ------------------------------------------------------------------ writing the inventory into a matter
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory_sheets(matter: dict, example: Path, readers: list[Callable] | None = None, *,
                     only: dict[str, set[str]] | None = None, notes: list | None = None) -> dict:
    """Read (or take from the cache) the inventory of the sheets of the figures in ``only`` (doc id -> figure
    keys; None: every sheet), store it on every copy of each sheet in the figure index, and write upright copies.
    ``readers``: callables path -> parsed read, each with ``.name``; None reads from the cache only.
    Returns {"read": n new reads, "cached": n, "missing": [sheet files with no inventory], "sheets": n}."""
    notes = notes if notes is not None else []
    example = Path(example)
    cache_f = example / "figures" / INVENTORY_CACHE
    cache = json.loads(cache_f.read_text(encoding="utf-8")) if cache_f.is_file() else {}
    docs = [d for d in [matter.get("spec") or {}] + list(matter.get("references", [])) if isinstance(d.get("figures"), dict)]
    stats = {"read": 0, "cached": 0, "missing": [], "sheets": 0}
    done: dict[str, dict] = {}
    for d in docs:
        did = d.get("id") or "application"
        want = None if only is None else only.get(did, set())
        if want is not None and not want:
            continue
        for key, e in d["figures"].items():
            if want is not None and figure_key(key) not in want:
                continue
            for s in e.get("sheets", []):
                digest = s.get("sha256")
                if digest in done:
                    s.update(done[digest])
                    continue
                path = example / s["file"]
                if not path.is_file() or _sha(path) != digest:
                    notes.append(f"{did} {key}: sheet {s.get('file')} missing or changed; not read")
                    continue
                stats["sheets"] += 1
                got = cache.get(digest, {})
                names = [r.name for r in readers] if readers else sorted(got)[:2]
                reads = []
                for i, nm in enumerate(names):
                    if nm in got:
                        stats["cached"] += 1
                    elif readers:
                        got[nm] = readers[i](str(path))
                        stats["read"] += 1
                        cache[digest] = got
                        cache_f.parent.mkdir(parents=True, exist_ok=True)
                        cache_f.write_text(json.dumps(cache, indent=1), encoding="utf-8")
                    if nm in got:
                        reads.append(got[nm])
                if len(reads) < 2:
                    stats["missing"].append(s["file"])
                    continue
                inv = combine(reads, names)
                add = {"inventory": inv}
                if inv["orientation"]:
                    up = upright_copy(path, inv["orientation"], path.parent / "upright")
                    up["file"] = str((path.parent / "upright" / up["file"]).relative_to(example)).replace("\\", "/")
                    add["upright"] = up
                done[digest] = add
                s.update(add)
    # every copy of a sheet (the same sheet under several figure keys) carries the same inventory
    for d in docs:
        for e in d["figures"].values():
            for s in e.get("sheets", []):
                if s.get("sha256") in done:
                    s.update(done[s["sha256"]])
    return stats


def main(argv=None) -> int:
    import argparse
    from .figures import mapped_figures
    ap = argparse.ArgumentParser(prog="python -m lexpile.patentprosecution.officeaction.load.inventory")
    ap.add_argument("example")
    ap.add_argument("--live", action="store_true", help="read uncached sheets with two models (Sonnet, Opus)")
    ap.add_argument("--all", action="store_true", help="every sheet, not only the figures the mappings cite")
    ap.add_argument("--docs", default="", help="comma-separated document ids to limit to")
    a = ap.parse_args(argv)
    ex = Path(a.example)
    mf = ex / "matter.json"
    matter = json.loads(mf.read_text(encoding="utf-8"))
    only = None if a.all else {k: v for k, v in mapped_figures(matter).items()}
    if a.docs:
        keep = set(a.docs.split(","))
        only = {k: (v if only is not None else None) for k, v in (only or {}).items() if k in keep} if only is not None \
            else {k: None for k in keep}
    readers = None
    if a.live:
        from .. import adapters as ad
        readers = [ad.claude_inventory_reader(m) for m in ad.FIGURE_MODELS]
    notes: list = []
    st = inventory_sheets(matter, ex, readers, only=only, notes=notes)
    matter.setdefault("source", {}).setdefault("figures", {})["inventory"] = {
        "loader": "lexpile.patentprosecution.officeaction.load.inventory", "version": INVENTORY_VERSION,
        "readers": [r.name for r in readers] if readers else "cache", "notes": notes}
    mf.write_text(json.dumps(matter, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(st))
    for n in notes:
        print("  -", n)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
