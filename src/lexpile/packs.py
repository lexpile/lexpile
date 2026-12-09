"""Pack loading: find a pack file, resolve `extends`, check internal consistency."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from jsonschema import Draft202012Validator


class PackError(Exception):
    """A pack could not be found, parsed or resolved."""


@dataclass
class Pack:
    id: str
    version: str
    description: str = ""
    source_kinds: dict = field(default_factory=dict)
    citation_templates: dict = field(default_factory=dict)
    types: dict = field(default_factory=dict)
    schemes: dict = field(default_factory=dict)
    grounds: dict = field(default_factory=dict)
    chain: list = field(default_factory=list)  # e.g. ["core@0.1.0", "us-patent-prosecution@0.1.0"]

    @property
    def ref(self) -> str:
        return f"{self.id}@{self.version}"


def _schema() -> dict:
    text = resources.files("lexpile").joinpath("schema/pack.schema.json").read_text("utf-8")
    return json.loads(text)


def _search_dirs() -> list[Path]:
    dirs = []
    extra = os.environ.get("LEXPILE_PACK_PATH", "")
    for part in extra.split(os.pathsep):
        if part:
            dirs.append(Path(part))
    dirs.append(Path(str(resources.files("lexpile").joinpath("packs"))))
    return dirs


def _split_ref(ref: str) -> tuple[str, str | None]:
    if "@" in ref:
        pid, ver = ref.split("@", 1)
        return pid, ver
    return ref, None


def _version_matches(actual: str, wanted: str | None) -> bool:
    if wanted is None:
        return True
    a, w = actual.split("."), wanted.split(".")
    return a[: len(w)] == w


def _read_raw(pid: str, wanted: str | None) -> dict:
    for d in _search_dirs():
        path = d / f"{pid}.json"
        if path.is_file():
            try:
                raw = json.loads(path.read_text("utf-8"))
            except json.JSONDecodeError as e:
                raise PackError(f"pack {pid}: invalid JSON in {path}: {e}") from e
            errors = sorted(Draft202012Validator(_schema()).iter_errors(raw), key=lambda e: e.path)
            if errors:
                msgs = "; ".join(f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors)
                raise PackError(f"pack {pid}: does not match pack schema: {msgs}")
            if raw["id"] != pid:
                raise PackError(f"pack file {path} declares id {raw['id']!r}, expected {pid!r}")
            if not _version_matches(raw["version"], wanted):
                raise PackError(f"pack {pid}: found version {raw['version']}, wanted {wanted}")
            return raw
    raise PackError(f"pack not found: {pid}" + (f"@{wanted}" if wanted else ""))


def _walk_requirements(reqs: list, fn) -> None:
    for r in reqs:
        if "any_of" in r:
            _walk_requirements(r["any_of"], fn)
        else:
            fn(r)


def _premise_alternatives(reqs: list) -> list:
    """A type's premise requirements as alternatives, each a list of (types, min) that must all hold.
    An `any_of` branch met by support alone needs no premises (an empty alternative)."""
    alts = [[]]
    for r in reqs:
        if "premises" in r:
            alts = [a + [(set(r["premises"]["types"]), r["premises"].get("min", 1))] for a in alts]
        elif "any_of" in r:
            alts = [a + b for sub in r["any_of"] for a in alts for b in _premise_alternatives([sub])]
    return alts


def _slots_meet(slots: list, reqs: list) -> bool:
    """Can one inference holding exactly a scheme's premise slots (each filled `min` times, by any of its
    types) meet these premise requirements? Side premises never count (§3.3)."""
    import itertools
    positions = [s["types"] for s in slots for _ in range(s.get("min", 1))][:10]
    for alt in _premise_alternatives(reqs):
        if not alt:
            return True
        for choice in itertools.product(*positions):
            if all(sum(1 for t in choice if t in types) >= n for types, n in alt):
                return True
    return False


def _check_consistency(pack: Pack) -> None:
    problems = []

    def check(req):
        if "support" in req:
            for k in req["support"]["kinds"]:
                if k not in pack.source_kinds:
                    problems.append(f"requirement names unknown source kind {k!r}")
        if "premises" in req:
            for t in req["premises"]["types"]:
                if t not in pack.types:
                    problems.append(f"requirement names unknown sentence type {t!r}")

    for tname, tdef in pack.types.items():
        before = len(problems)
        _walk_requirements(tdef.get("requires", []), check)
        for i in range(before, len(problems)):
            problems[i] = f"type {tname!r}: {problems[i]}"
    for sname, scheme in pack.schemes.items():
        for slot in scheme.get("premises", []) + scheme.get("side_premises", []):
            for t in slot["types"]:
                if t not in pack.types:
                    problems.append(f"scheme {sname!r}: names unknown sentence type {t!r}")
            for k in slot.get("kinds", []):
                if k not in pack.source_kinds:
                    problems.append(f"scheme {sname!r}: names unknown source kind {k!r}")
    for tname, tdef in pack.types.items():
        found = set()
        _walk_requirements(tdef.get("requires", []), lambda r: found.update(r))
        kind = tdef.get("kind")
        if kind == "sourced" and "support" not in found:
            problems.append(f"type {tname!r}: kind 'sourced' but no support requirement")
        if kind == "derived" and "premises" not in found:
            problems.append(f"type {tname!r}: kind 'derived' but no premises requirement")
        if kind in ("posited", "stipulated", "non_assertive") and tdef.get("requires"):
            problems.append(f"type {tname!r}: kind {kind!r} may not carry requirements")
        for aname, adef in tdef.get("attributes", {}).items():
            extra = set(adef.get("needs_answer", [])) - set(adef["values"])
            if extra:
                problems.append(f"type {tname!r}: attribute {aname!r} needs_answer lists unknown values {sorted(extra)}")
    for gname, ground in pack.grounds.items():
        for s in ground["schemes"]:
            if s not in pack.schemes:
                problems.append(f"ground {gname!r}: names unknown scheme {s!r}")
    derived = {t: d for t, d in pack.types.items() if d.get("kind") == "derived"}
    if derived and not problems:  # a scheme whose own premises meet no derived type cannot be concluded (§10.2)
        for sname, scheme in pack.schemes.items():
            slots = scheme.get("premises", [])
            if slots and not any(_slots_meet(slots, d.get("requires", [])) for d in derived.values()):
                problems.append(f"scheme {sname!r}: its premises meet the premise requirements of no derived type")
    if problems:
        raise PackError(f"pack {pack.ref} is inconsistent: " + "; ".join(problems))


def load_pack(ref: str, _seen: tuple = ()) -> Pack:
    """Load a pack by reference ("id" or "id@version"), resolving `extends`."""
    pid, wanted = _split_ref(ref)
    if pid in _seen:
        raise PackError(f"circular extends: {' -> '.join(_seen + (pid,))}")
    raw = _read_raw(pid, wanted)

    if "extends" in raw:
        base = load_pack(raw["extends"], _seen + (pid,))
        pack = Pack(
            id=raw["id"],
            version=raw["version"],
            description=raw.get("description", ""),
            source_kinds={**base.source_kinds, **raw.get("source_kinds", {})},
            citation_templates={**base.citation_templates, **raw.get("citation_templates", {})},
            types={**base.types, **raw.get("types", {})},
            schemes={**base.schemes, **raw.get("schemes", {})},
            grounds={**base.grounds, **raw.get("grounds", {})},
            chain=base.chain + [f"{raw['id']}@{raw['version']}"],
        )
    else:
        pack = Pack(
            id=raw["id"],
            version=raw["version"],
            description=raw.get("description", ""),
            source_kinds=dict(raw.get("source_kinds", {})),
            citation_templates=dict(raw.get("citation_templates", {})),
            types=dict(raw.get("types", {})),
            schemes=dict(raw.get("schemes", {})),
            grounds=dict(raw.get("grounds", {})),
            chain=[f"{raw['id']}@{raw['version']}"],
        )
    _check_consistency(pack)
    return pack
