"""Reading, writing and schema-checking Lexpile documents."""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from importlib import resources
from pathlib import Path

from jsonschema import Draft202012Validator

FORMAT_VERSION = "0.3"


@lru_cache(maxsize=1)
def document_schema() -> dict:
    text = resources.files("lexpile").joinpath("schema/document.schema.json").read_text("utf-8")
    return json.loads(text)


def schema_errors(doc: dict) -> list[tuple[str, str]]:
    """Return (json-path, message) pairs for every schema violation."""
    validator = Draft202012Validator(document_schema())
    out = []
    for e in sorted(validator.iter_errors(doc), key=lambda e: list(map(str, e.path))):
        out.append(("/" + "/".join(map(str, e.path)), e.message))
    return out


def load_document(path: str | Path) -> dict:
    return json.loads(Path(path).read_text("utf-8"))


def save_document(doc: dict, path: str | Path) -> None:
    Path(path).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", "utf-8")


def new_document(doc_id: str, title: str, pack: str, metadata: dict | None = None) -> dict:
    doc = {
        "lexpile": FORMAT_VERSION,
        "id": doc_id,
        "title": title,
        "pack": pack,
        "sources": [],
        "sentences": [],
    }
    if metadata:
        doc["metadata"] = metadata
    return doc


def _repin(pack_ref: str) -> str:
    """Re-pin a pack reference to the installed pack's major.minor version."""
    from .packs import load_pack  # local import: packs does not depend on model
    pid = pack_ref.split("@", 1)[0]
    current = load_pack(pid).version.split(".")
    return f"{pid}@{'.'.join(current[:2])}"


def _migrate_01_to_02(doc: dict) -> dict:
    """Each sentence's `depends_on` becomes one inference."""
    out = {k: v for k, v in doc.items() if k != "sentences"}
    out["lexpile"] = "0.2"
    sentences, inferences = [], list(doc.get("inferences", []))
    taken = {s["id"] for s in doc["sentences"]}
    for s in doc["sentences"]:
        s = dict(s)
        deps = s.pop("depends_on", None)
        if deps:
            iid = f"i-{s['id']}"
            while iid in taken:
                iid += "x"
            taken.add(iid)
            inferences.append({"id": iid, "conclusion": s["id"], "premises": deps})
        sentences.append(s)
    out["sentences"] = sentences
    if inferences:
        out["inferences"] = inferences
    return out


def migrate(doc: dict) -> dict:
    """Upgrade a v0.1 or v0.2 document to the current format.

    v0.1 -> v0.2: `depends_on` becomes inference objects.
    v0.2 -> v0.3: nothing is removed; v0.3 only adds optional fields. A `scheme` naming
    something the pack does not declare will now be reported by the validator.
    The pack reference is re-pinned to the installed pack's major.minor version.
    """
    version = doc.get("lexpile")
    if version == FORMAT_VERSION:
        return doc
    if version not in ("0.1", "0.2"):
        raise ValueError(f"cannot migrate format version {version!r}")
    if version == "0.1":
        doc = _migrate_01_to_02(doc)
    out = dict(doc)
    out["lexpile"] = FORMAT_VERSION
    out["pack"] = _repin(doc["pack"])
    return out


def fingerprint(doc: dict, target: dict) -> str | None:
    """A short hash of what a doubt or note was looking at, so it can be flagged as stale
    when the target changes. None if the target does not exist."""
    kind, tid = target["kind"], target["id"]
    basis = None
    if kind in ("sentence", "support"):
        s = next((x for x in doc["sentences"] if x["id"] == tid), None)
        if s is not None and kind == "sentence":
            basis = {"type": s["type"], "text": s["text"]}
        elif s is not None:
            links = s.get("support", [])
            i = target.get("index", -1)
            if 0 <= i < len(links):
                basis = {"text": s["text"], **{k: links[i].get(k) for k in
                                                ("source", "locator", "quote", "whole_source")}}
    elif kind == "inference":
        inf = next((x for x in doc.get("inferences", []) if x["id"] == tid), None)
        if inf is not None:
            basis = {k: inf.get(k) for k in ("conclusion", "premises", "side_premises", "scheme")}
    elif kind == "doubt":
        d = next((x for x in doc.get("doubts", []) if x["id"] == tid), None)
        if d is not None:
            basis = {"text": d["text"], "target": d["target"]}
    if basis is None:
        return None
    blob = json.dumps(basis, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:16]


def index(items: list[dict]) -> dict[str, dict]:
    return {item["id"]: item for item in items}
