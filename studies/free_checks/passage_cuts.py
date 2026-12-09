"""How much text the passage index drops when it cuts a paragraph at a 'heading' (passages._HEADING).

For each reference text in the examples, re-find the paragraph markers the way passages.paragraphs()
does, and compare the raw segment between two markers with the passage kept in matter.json.
Pure code. Writes results_passage_cuts.json.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT / "snap" / "src"))
from patents.load.passages import _HEADING, _MARK  # noqa: E402
from patents.model import normalize  # noqa: E402

ROOT = OUT / "snap" / "examples"
res = {}
for case in ["real_19082775", "real_19658292", "real_18411942"]:
    m = json.loads((ROOT / case / "matter.json").read_text(encoding="utf-8"))
    srcs = [(r["id"], ROOT / case / r["text_file"], r.get("passages", {})) for r in m["references"]
            if r.get("text_file") and r.get("kind") != "office_action"]
    srcs.append(("spec", ROOT / case / "spec.txt", m["spec"].get("passages", {})))
    for rid, path, kept in srcs:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        marks, last = [], None
        for mm in _MARK.finditer(text):
            n = int(mm[1])
            if mm.start() > 0 and text[mm.start() - 1] not in "\n ":
                continue
            if last is None or last < n <= last + 3:
                marks.append(mm)
                last = n
        cut = []
        skipped_markers = len([1 for mm in _MARK.finditer(text)]) - len(marks)
        for i, mm in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            seg = text[mm.end():end]
            h = _HEADING.search(seg)
            if not h:
                continue
            dropped = re.sub(r"\s+", " ", seg[h.start():]).strip()
            key = f"[{mm[1]}]"
            kept_txt = kept.get(key, "")
            if i + 1 == len(marks):
                continue  # the last paragraph runs to the end of the file (claims etc.); not a cut
            wd = len(dropped.split())
            if wd:
                cut.append({"para": key, "heading": h.group(0).strip()[:60], "words_dropped": wd,
                            "kept_words": len(kept_txt.split()), "dropped_start": dropped[:100]})
        res[f"{case}:{rid}"] = {"markers_used": len(marks), "markers_treated_as_text": skipped_markers,
                                "paragraphs_cut_at_heading": len(cut),
                                "cut_dropping_over_20_words": sum(1 for c in cut if c["words_dropped"] > 20),
                                "examples": sorted(cut, key=lambda c: -c["words_dropped"])[:6]}
(OUT / "results_passage_cuts.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
for k, v in res.items():
    print(k, {x: v[x] for x in v if x != "examples"})
    for e in v["examples"][:3]:
        print("    ", e)
