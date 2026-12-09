"""Read one composite pipeline run's case pack: the structured fields only.

A run directory looks like ``runs/<app>-<stamp>/`` with ``01-pack/matter``
(the record), ``02-et/ELEMENT-TABLE.json`` (the examiner's element mappings as
the pipeline read them) and ``03-b/matter/OUT/inventory.json`` (the pipeline's
inventory of the action: rejections, claim statuses, objections). Nothing here
reads prose; that is ``reading.py``'s job.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from ..parse import depends_on


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class Pack:
    run: Path
    matter: Path                      # 01-pack/matter
    files: dict[str, Path] = field(default_factory=dict)   # role -> path actually used
    biblio: dict = field(default_factory=dict)
    claims: dict[int, str] = field(default_factory=dict)
    cancelled: list[int] = field(default_factory=list)
    refs: list[dict] = field(default_factory=list)          # pack-info refs
    inventory: dict = field(default_factory=dict)
    et: dict | None = None
    notes: list[str] = field(default_factory=list)          # what was missing or odd
    tail: str | None = None   # lane REALSET: first words of the section after the last rejection (reading.spans)

    @property
    def action_text(self) -> str:
        return self.files["action"].read_text(encoding="utf-8")

    @property
    def rows(self) -> list[dict]:
        return list(self.et["rows"]) if self.et else []

    def provenance(self) -> dict:
        return {role: {"path": str(p.relative_to(self.run)).replace("\\", "/"), "sha256": sha256(p)}
                for role, p in sorted(self.files.items())}


# ------------------------------------------------------------------ claims
_HEAD = re.compile(r"^#.*$|^What is claimed is:\s*", re.M)


def split_claims(text: str) -> dict[int, str]:
    """A claim file into {number: text}.

    Handles one claim per paragraph ("1. A ...") and the run-on form some
    captures have ("What is claimed is: 1 1. An ... 2 2. The ..."). Claims are
    found in order: claim n+1 must start after claim n.
    """
    body = _HEAD.sub(" ", text)
    starts: list[tuple[int, int, int]] = []  # number, marker start, text start
    pos, n = 0, 1
    while True:
        m = re.compile(rf"(?:(?<=\s)|^)(?:{n}\s+)?{n}\s*\.\s+(?=\S)").search(body, pos)
        if not m:
            break
        starts.append((n, m.start(), m.end()))
        pos, n = m.end(), n + 1
    out = {}
    for i, (num, _, s) in enumerate(starts):
        e = starts[i + 1][1] if i + 1 < len(starts) else len(body)
        out[num] = re.sub(r"\s+", " ", body[s:e]).strip()
    return out


def claim_parent(text: str) -> int | None:
    return depends_on(text)


# ------------------------------------------------------------------ loading
def read_pack(run: str | Path) -> Pack:
    run = Path(run)
    matter = run / "01-pack" / "matter"
    if not matter.is_dir():
        raise FileNotFoundError(f"{run}: no 01-pack/matter")
    p = Pack(run, matter)
    rec = matter / "record"

    def use(role: str, *cands: Path, required: bool = True) -> Path | None:
        for c in cands:
            if c.is_file():
                p.files[role] = c
                return c
        if required:
            raise FileNotFoundError(f"{run}: none of {[str(c) for c in cands]}")
        p.notes.append(f"no {role} file in the pack")
        return None

    use("action", rec / "oa" / "oa.txt")
    use("action_pages", rec / "oa" / "oa-pages.txt", required=False)
    use("claims", rec / "app" / "claims.md", run / "03-b" / "matter" / "record" / "app" / "claims.md")
    use("spec", rec / "app" / "spec.txt", run / "03-b" / "matter" / "record" / "app" / "spec.txt")
    use("spec_pageline", rec / "app" / "SPEC-PAGELINE.txt", required=False)
    b = use("biblio", rec / "biblio.json", required=False)
    p.biblio = _json(b) if b else {}
    pi = use("pack_info", run / "01-pack" / "pack-info.json", required=False)
    p.refs = _json(pi).get("refs", []) if pi else []
    inv = use("inventory", run / "03-b" / "matter" / "OUT" / "inventory.json",
              run / "03-b" / "matter" / "OUT" / "inventory.parsed.json", required=False)
    p.inventory = _json(inv) if inv else {}
    et = use("element_table", run / "02-et" / "ELEMENT-TABLE.json", matter / "ET-ROWS.json", required=False)
    if et:
        p.et = _json(et)
    else:
        info = run / "02-et" / "et-info.json"
        why = _json(info).get("why_not") if info.is_file() else None
        p.notes.append(f"no element table for this case ({'; '.join(why) if why else 'no file'})")

    p.claims = split_claims(p.files["claims"].read_text(encoding="utf-8"))
    p.cancelled = [n for n, t in p.claims.items() if re.fullmatch(r"\(?cancell?ed\)?\.?", t.strip(), re.I)]
    for r in p.refs:
        for key in ("text", "cache"):
            if r.get(key):
                f = matter / r[key]
                if f.is_file():
                    p.files[f"ref:{r['name']}:{key}"] = f
    return p


# ------------------------------------------------------------------ helpers
GROUND = {"102": "102", "103": "103", "112(a)": "112a", "112a": "112a", "112(b)": "112b", "112b": "112b",
          "101": "101", "odp": "odp", "double_patenting": "odp"}


def ground_of(basis: str | None) -> str:
    return GROUND.get((basis or "").strip().lower(), "other")


def statute_of(s: str) -> str:
    """'35 U.S.C. 102(a)(1)' -> '102(a)(1)'."""
    m = re.search(r"(10[123]|112)(\([a-z0-9]+\))*", s or "")
    return m[0] if m else (s or "")


def pack_rejections(p: Pack) -> list[dict]:
    """The pipeline's rejection list, as plain dicts: id, ground, statute, claims, references."""
    out = []
    for r in p.inventory.get("rejections", []):
        names = []
        for ref in r.get("refs", []):
            nm = ref_name(p, ref)
            if nm and nm not in names:
                names.append(nm)
        out.append({"id": r["id"], "ground": ground_of(r.get("basis")),
                    "statute": statute_of(r.get("statute", "")) if ground_of(r.get("basis")) != "odp"
                    else r.get("statute", ""),
                    "claims": list(r.get("claims", [])), "references": names,
                    "text": r.get("text", ""), "action_pages": r.get("action_pages", "")})
    return out


def ref_name(p: Pack, ref: dict) -> str | None:
    """A pipeline reference entry -> the pack-info reference name, by number or name."""
    canon = re.sub(r"[^0-9A-Z]", "", (ref.get("canonical") or ref.get("number") or "").upper())
    for r in p.refs:
        num = re.sub(r"[^0-9A-Z]", "", r["number"].upper())
        if canon and (canon == num or canon.startswith(num) or num.startswith(canon)
                      or canon.lstrip("US") == num.lstrip("US")[:len(canon.lstrip("US"))]):
            return r["name"]
        if ref.get("name") and ref["name"].lower() == r["name"].lower():
            return r["name"]
    return ref.get("name")
