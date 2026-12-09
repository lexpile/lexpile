"""Probe added after the run (regression hunt, step 5): a VERBATIM quotation whose words include a bracketed label of
the source ("[P0090]", "[0147]", "[P0018-P0019]"). Should pass. Code only, no model call.

Usage: python -B bracket_probe.py <snap dir> <out json>. Every occurrence of the library's own bracket pattern
(model._BRACKET at 59e5288: \\[([^\\]\\s.]{1,12})\\]) in a passage of the three matters; the quotation is the source
text from 3 words before to 5 words after it, at that passage's own key. Same items for both snapshots.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SNAP = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(SNAP / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import guard  # noqa: E402,F401
from patents import judge as J  # noqa: E402
from patents.model import Matter, Pincite  # noqa: E402

assert J.config.judge is None
BR = re.compile(r"\[([^\]\s.]{1,12})\]")
out = []
for case in ["19082775", "19658292", "18411942"]:
    m = Matter.from_json(SNAP / "examples" / f"real_{case}" / "matter.json")
    for r in list(m.references.values()) + ([m.spec] if m.spec else []):
        for k, v in r.passages.items():
            for mm in BR.finditer(v):
                pre = v[:mm.start()].split()[-3:]
                post = v[mm.end():].split()[:5]
                if len(pre) < 3 or len(post) < 5:
                    continue
                q = re.sub(r"\s+", " ", (" ".join(pre) + (" " if v[mm.start() - 1:mm.start()].isspace() else "")
                                         + mm.group() + (" " if v[mm.end():mm.end() + 1].isspace() else "")
                                         + " ".join(post))).strip()
                if re.sub(r"\s+", " ", q) not in re.sub(r"\s+", " ", v):
                    continue  # keep only literal substrings of the passage (whitespace collapsed)
                with J.lenient():
                    p = Pincite(r, k, q)
                out.append({"case": case, "ref_id": r.id, "where": k, "quote": q, "status": p.status,
                            "allowances": p.allowances, "note": p.note[:200]})
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
print(len(out), {s: sum(1 for x in out if x["status"] == s) for s in ("verified", "found", "failed")})
