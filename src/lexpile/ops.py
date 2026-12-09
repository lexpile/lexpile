"""Document operations used by the MCP server (and usable directly)."""

from __future__ import annotations

import copy
import os
import re
from pathlib import Path

from .model import fingerprint, load_document, new_document, save_document, schema_errors
from .packs import load_pack
from . import reliance
from .resolve import run_resolvers
from .render import render_audit, render_filing, render_record
from .validate import all_premises, target_exists, validate

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


class OpsError(Exception):
    pass


class Store:
    """A folder of documents, one JSON file per document id."""

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root or os.environ.get("LEXPILE_HOME", "lexpile-docs"))
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, doc_id: str) -> Path:
        if not _SAFE_ID.match(doc_id):
            raise OpsError(f"invalid document id {doc_id!r}")
        return self.root / f"{doc_id}.json"

    def get(self, doc_id: str) -> dict:
        p = self._path(doc_id)
        if not p.exists():
            raise OpsError(f"no document {doc_id!r}")
        return load_document(p)

    def put(self, doc: dict) -> None:
        errs = schema_errors(doc)
        if errs:
            raise OpsError("document would not match the schema: " + "; ".join(f"{p}: {m}" for p, m in errs))
        save_document(doc, self._path(doc["id"]))

    def list(self) -> list[str]:
        return sorted(p.stem for p in self.root.glob("*.json"))

    # --- operations -------------------------------------------------------------

    def create(self, doc_id: str, title: str, pack: str, metadata: dict | None = None) -> dict:
        if self._path(doc_id).exists():
            raise OpsError(f"document {doc_id!r} already exists")
        load_pack(pack)  # fail early on a bad pack reference
        doc = new_document(doc_id, title, pack, metadata)
        self.put(doc)
        return doc

    def add_section(self, doc_id: str, section_id: str, heading: str) -> dict:
        doc = self.get(doc_id)
        if any(s["id"] == section_id for s in doc.get("sections", [])):
            raise OpsError(f"section {section_id!r} already exists")
        doc.setdefault("sections", []).append({"id": section_id, "heading": heading})
        self.put(doc)
        return doc

    def add_source(self, doc_id: str, source: dict) -> dict:
        doc = self.get(doc_id)
        if any(s["id"] == source.get("id") for s in doc["sources"]):
            raise OpsError(f"source {source.get('id')!r} already exists")
        doc["sources"].append(source)
        self.put(doc)
        return doc

    def add_sentence(self, doc_id: str, sentence: dict, after: str | None = None) -> list[dict]:
        """Insert a sentence (at the end, or after `after`). Returns its validation issues."""
        doc = self.get(doc_id)
        ids = [s["id"] for s in doc["sentences"]]
        if sentence.get("id") in ids:
            raise OpsError(f"sentence {sentence.get('id')!r} already exists")
        if after is None:
            doc["sentences"].append(sentence)
        else:
            if after not in ids:
                raise OpsError(f"no sentence {after!r} to insert after")
            doc["sentences"].insert(ids.index(after) + 1, sentence)
        self.put(doc)
        return self._issues_for(doc, sentence["id"])

    def update_sentence(self, doc_id: str, sentence_id: str, changes: dict) -> list[dict]:
        """Replace fields of a sentence. A value of None removes that field. The id cannot change."""
        if "id" in changes:
            raise OpsError("a sentence id cannot be changed; remove and re-add instead")
        doc = self.get(doc_id)
        s = self._find(doc, sentence_id)
        for k, v in changes.items():
            if v is None:
                s.pop(k, None)
            else:
                s[k] = v
        self.put(doc)
        return self._issues_for(doc, sentence_id)

    def remove_sentence(self, doc_id: str, sentence_id: str, force: bool = False) -> dict:
        """Remove a sentence. Refuses if an inference, challenge, scope or doubt uses it, unless
        force=True; with force, inferences concluding at it are removed, it is dropped from
        others' premises and from scopes, and doubts about it are removed."""
        doc = self.get(doc_id)
        self._find(doc, sentence_id)
        infs = doc.get("inferences", [])
        doubts = [d for d in doc.get("doubts", [])
                  if d["target"]["kind"] in ("sentence", "support") and d["target"]["id"] == sentence_id]
        users = sorted({i["id"] for i in infs if sentence_id in all_premises(i) or i["conclusion"] == sentence_id}
                       | {s["id"] for s in doc["sentences"] if sentence_id in s.get("challenges", [])}
                       | {sc["id"] for sc in doc.get("scopes", [])
                          if sentence_id in sc["assumptions"] or sc.get("conclusion") == sentence_id}
                       | {d["id"] for d in doubts})
        if users and not force:
            raise OpsError(f"{sentence_id!r} is used by {users}; pass force=true to remove anyway")
        removed_inferences, kept = [], []
        for i in infs:
            if i["conclusion"] == sentence_id:
                removed_inferences.append(i["id"])
                continue
            if sentence_id in all_premises(i):
                i = dict(i, premises=[p for p in i["premises"] if p != sentence_id])
                if "side_premises" in i:
                    i["side_premises"] = [p for p in i["side_premises"] if p != sentence_id]
                    if not i["side_premises"]:
                        i.pop("side_premises")
                if not i["premises"]:
                    removed_inferences.append(i["id"])
                    continue
            kept.append(i)
        if infs:
            doc["inferences"] = kept
        for s in doc["sentences"]:
            if sentence_id in s.get("challenges", []):
                s["challenges"] = [c for c in s["challenges"] if c != sentence_id]
                if not s["challenges"]:
                    s.pop("challenges")
        removed_scopes = []
        if "scopes" in doc:
            kept_scopes = []
            for sc in doc["scopes"]:
                sc = dict(sc, assumptions=[a for a in sc["assumptions"] if a != sentence_id])
                if sc.get("conclusion") == sentence_id:
                    sc.pop("conclusion")
                if sc["assumptions"]:
                    kept_scopes.append(sc)
                else:
                    removed_scopes.append(sc["id"])
            doc["scopes"] = kept_scopes
            for s in doc["sentences"]:
                if s.get("scope") in removed_scopes:
                    s.pop("scope")
        if doubts:
            gone = {d["id"] for d in doubts}
            doc["doubts"] = [d for d in doc["doubts"] if d["id"] not in gone]
        for issue in doc.get("issues", []):
            if sentence_id in issue.get("raised_by", []):
                issue["raised_by"] = [r for r in issue["raised_by"] if r != sentence_id]
        doc["sentences"] = [s for s in doc["sentences"] if s["id"] != sentence_id]
        for key in ("inferences", "scopes", "doubts"):
            if key in doc and not doc[key]:
                doc.pop(key)
        self.put(doc)
        return {"removed": sentence_id, "removed_inferences": removed_inferences,
                "removed_scopes": removed_scopes, "were_used_by": users}

    def add_inference(self, doc_id: str, inference: dict) -> list[dict]:
        """Add an inference {id, conclusion, premises, side_premises?, scheme?, declaration?}.
        Returns issues for it and its conclusion."""
        doc = self.get(doc_id)
        ids = {i["id"] for i in doc.get("inferences", [])} | {s["id"] for s in doc["sentences"]}
        if inference.get("id") in ids:
            raise OpsError(f"id {inference.get('id')!r} is already used")
        doc.setdefault("inferences", []).append(inference)
        self.put(doc)
        return self._issues_for(doc, inference.get("conclusion"), inference["id"])

    def update_inference(self, doc_id: str, inference_id: str, changes: dict) -> list[dict]:
        if "id" in changes:
            raise OpsError("an inference id cannot be changed")
        doc = self.get(doc_id)
        inf = next((i for i in doc.get("inferences", []) if i["id"] == inference_id), None)
        if inf is None:
            raise OpsError(f"no inference {inference_id!r}")
        for k, v in changes.items():
            if v is None:
                inf.pop(k, None)
            else:
                inf[k] = v
        self.put(doc)
        return self._issues_for(doc, inf["conclusion"], inference_id)

    def remove_inference(self, doc_id: str, inference_id: str) -> dict:
        doc = self.get(doc_id)
        before = len(doc.get("inferences", []))
        doc["inferences"] = [i for i in doc.get("inferences", []) if i["id"] != inference_id]
        if len(doc["inferences"]) == before:
            raise OpsError(f"no inference {inference_id!r}")
        if not doc["inferences"]:
            doc.pop("inferences")
        self.put(doc)
        return {"removed": inference_id}

    def move_sentence(self, doc_id: str, sentence_id: str, after: str | None) -> dict:
        """Move a sentence to just after `after` (None = to the start)."""
        doc = self.get(doc_id)
        s = self._find(doc, sentence_id)
        rest = [x for x in doc["sentences"] if x["id"] != sentence_id]
        if after is None:
            rest.insert(0, s)
        else:
            pos = next((i for i, x in enumerate(rest) if x["id"] == after), None)
            if pos is None:
                raise OpsError(f"no sentence {after!r}")
            rest.insert(pos + 1, s)
        doc["sentences"] = rest
        self.put(doc)
        return {"order": [x["id"] for x in rest]}

    def set_verification(self, doc_id: str, sentence_id: str, support_index: int, status: str | None = None,
                         by: str | None = None, note: str | None = None, at: str | None = None,
                         checks: dict | None = None) -> dict:
        """Record a check on one support link. `checks` holds the named mechanical checks
        (exists, identity, locator, quote: pass | fail | na | unresolved). If `status` is
        omitted it is derived from them: any fail -> failed, any unresolved -> unresolved,
        otherwise verified."""
        doc = self.get(doc_id)
        s = self._find(doc, sentence_id)
        links = s.get("support", [])
        if not 0 <= support_index < len(links):
            raise OpsError(f"{sentence_id!r} has {len(links)} support link(s); index {support_index} is out of range")
        if status is None:
            if not checks:
                raise OpsError("give a status, or checks to derive one from")
            values = set(checks.values())
            status = "failed" if "fail" in values else "unresolved" if "unresolved" in values else "verified"
        v = {"status": status}
        if checks:
            v["checks"] = checks
        for k, val in (("by", by), ("at", at), ("note", note)):
            if val:
                v[k] = val
        links[support_index]["verification"] = v
        self.put(doc)
        return links[support_index]

    def add_issue(self, doc_id: str, issue: dict) -> list[dict]:
        """Declare something the document must answer: {id, title, ground?, raised_by?: [sentence ids]}.
        A sentence disposes of it by listing the id in its `resolves`. Returns document-level issues."""
        doc = self.get(doc_id)
        if any(i["id"] == issue.get("id") for i in doc.get("issues", [])):
            raise OpsError(f"issue {issue.get('id')!r} already exists")
        doc.setdefault("issues", []).append(issue)
        self.put(doc)
        report = validate(copy.deepcopy(doc))
        return [i.to_dict() for i in report.issues if repr(issue["id"]) in i.message]

    # --- scopes, doubts, judgments (v0.3) ---------------------------------------

    def add_scope(self, doc_id: str, scope: dict) -> list[dict]:
        """Add a scope {id, assumptions: [sentence ids], conclusion?, label?}. Returns its issues."""
        doc = self.get(doc_id)
        if any(sc["id"] == scope.get("id") for sc in doc.get("scopes", [])):
            raise OpsError(f"scope {scope.get('id')!r} already exists")
        doc.setdefault("scopes", []).append(scope)
        self.put(doc)
        related = set(scope.get("assumptions", [])) | {scope.get("conclusion")}
        report = validate(copy.deepcopy(doc))
        return [i.to_dict() for i in report.issues
                if i.sentence in related or repr(scope["id"]) in i.message]

    def add_doubt(self, doc_id: str, doubt: dict) -> dict:
        """Raise a doubt {id, target: {kind, id, index?}, text, kind?, raised_by?}. It starts
        open and records a fingerprint of its target, so it is flagged if the target changes."""
        doc = self.get(doc_id)
        if any(d["id"] == doubt.get("id") for d in doc.get("doubts", [])):
            raise OpsError(f"doubt {doubt.get('id')!r} already exists")
        doubt = dict(doubt)
        doubt.setdefault("status", "open")
        target = doubt.get("target")
        if not isinstance(target, dict) or "kind" not in target or "id" not in target:
            raise OpsError("a doubt needs a target {kind, id}")
        doc.setdefault("doubts", []).append(doubt)
        errs = schema_errors(doc)
        if errs:
            raise OpsError("document would not match the schema: " + "; ".join(f"{p}: {m}" for p, m in errs))
        if not target_exists({**doc, "doubts": doc["doubts"][:-1]}, target):
            raise OpsError(f"doubt targets a missing {target['kind']} {target['id']!r}")
        doubt["target_fingerprint"] = fingerprint(doc, target)
        self.put(doc)
        return doubt

    def update_doubt(self, doc_id: str, doubt_id: str, status: str, resolved_by: dict | None = None,
                     note: str | None = None, sentences: list | None = None, at: str | None = None) -> dict:
        """Move a doubt along its lifecycle: open -> sustained | refuted -> addressed | accepted.
        Closing statuses record who closed it and how."""
        doc = self.get(doc_id)
        d = next((x for x in doc.get("doubts", []) if x["id"] == doubt_id), None)
        if d is None:
            raise OpsError(f"no doubt {doubt_id!r}")
        d["status"] = status
        if status in ("open", "sustained"):
            d.pop("resolution", None)
            d.pop("resolved_by", None)
        else:
            resolution = {k: v for k, v in (("note", note), ("sentences", sentences), ("at", at)) if v}
            if resolution:
                d["resolution"] = resolution
            if resolved_by:
                d["resolved_by"] = resolved_by
        self.put(doc)
        issues = [i.to_dict() for i in validate(copy.deepcopy(doc)).for_doubt(doubt_id)]
        return {"doubt": d, "issues": issues}

    def record_judgment(self, doc_id: str, judgment: dict) -> dict:
        """Append one model or human judgment to the document's log: {target, by, answer,
        prompt_version?, shown?, span?, flag?, at?}. The log is append-only."""
        doc = self.get(doc_id)
        target = judgment.get("target")
        if not isinstance(target, dict) or "kind" not in target or "id" not in target:
            raise OpsError("a judgment needs a target {kind, id}")
        doc.setdefault("judgments", []).append(judgment)
        errs = schema_errors(doc)
        if errs:
            raise OpsError("document would not match the schema: " + "; ".join(f"{p}: {m}" for p, m in errs))
        if not target_exists(doc, target):
            raise OpsError(f"judgment targets a missing {target['kind']} {target['id']!r}")
        self.put(doc)
        return {"recorded": len(doc["judgments"])}

    def resolve(self, doc_id: str, resolvers: list, recheck: bool = False) -> list[dict]:
        """Run resolvers over the document's support links and save the result."""
        doc, results = run_resolvers(self.get(doc_id), resolvers, recheck=recheck)
        self.put(doc)
        return results

    # --- queries (SPEC §11) ----------------------------------------------------

    def query(self, doc_id: str, what: str, ref: str | None = None):
        doc = self.get(doc_id)
        try:
            if what == "work-queue":
                return reliance.work_queue(doc)
            if ref is None:
                raise OpsError(f"query {what!r} needs an id")
            if what == "status":
                return reliance.standing(doc, ref)
            if what == "basis":
                return reliance.basis(doc, ref)
            if what == "errata":
                return reliance.errata(doc, ref)
        except KeyError as e:
            raise OpsError(str(e.args[0])) from e
        raise OpsError("query must be one of: work-queue, status, basis, errata")

    def check(self, doc_id: str, level: str = "draft") -> dict:
        return validate(self.get(doc_id), level=level).to_dict()

    def render(self, doc_id: str, mode: str = "filing", level: str = "review") -> str:
        doc = self.get(doc_id)
        if mode == "filing":
            return render_filing(doc)
        if mode == "audit":
            return render_audit(doc, level=level)
        if mode == "record":
            return render_record(doc)
        raise OpsError("mode must be 'filing', 'audit' or 'record'")

    # --- helpers ---------------------------------------------------------------

    @staticmethod
    def _find(doc: dict, sentence_id: str) -> dict:
        for s in doc["sentences"]:
            if s["id"] == sentence_id:
                return s
        raise OpsError(f"no sentence {sentence_id!r}")

    @staticmethod
    def _issues_for(doc: dict, sentence_id: str | None, inference_id: str | None = None) -> list[dict]:
        report = validate(copy.deepcopy(doc))
        return [i.to_dict() for i in report.issues
                if (sentence_id and i.sentence == sentence_id) or (inference_id and i.inference == inference_id)]


def describe_pack(ref: str) -> dict:
    pack = load_pack(ref)
    return {
        "pack": pack.ref,
        "inherits": pack.chain,
        "description": pack.description,
        "source_kinds": pack.source_kinds,
        "types": pack.types,
        "schemes": pack.schemes,
        "grounds": pack.grounds,
    }
