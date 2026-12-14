"""Release checks (0.3.1): the version is stated the same everywhere, the changelog has an entry for it, and every
issue code the source can raise is named in docs/OFFICEACTION.md. Code only; no model, no network."""
from __future__ import annotations

import ast
import re
from pathlib import Path

import lexpile
from lexpile.patentprosecution import officeaction

ROOT = Path(__file__).parent.parent
OA = ROOT / "src" / "lexpile" / "patentprosecution" / "officeaction"
CODE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+|misread")
# the helpers that take an issue code as their first argument (Issue itself and the local err/warn/add/... wrappers)
RAISERS = {"Issue", "err", "warn", "add", "_hit", "info", "note"}


def _raised_codes() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for name in ("response.py", "exegize.py", "prose.py", "review.py"):
        tree = ast.parse((OA / name).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call) or not n.args:
                continue
            f = n.func
            fn = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None
            a = n.args[0]
            vals = [a] if isinstance(a, ast.Constant) else [a.body, a.orelse] if isinstance(a, ast.IfExp) else []
            # "(warn if level == 'draft' else err)(code, ...)": a call whose callee is itself an expression
            if fn is None and isinstance(f, ast.IfExp):
                fn = "Issue"
            if fn not in RAISERS:
                continue
            for v in vals:
                if isinstance(v, ast.Constant) and isinstance(v.value, str) and CODE.fullmatch(v.value):
                    out.setdefault(v.value, set()).add(name)
    for c in ("absence-contradicted", "absence-term-found"):  # _hit(code) also raises code + "-cleared"
        out.setdefault(c + "-cleared", set()).add("response.py")
    from lexpile.patentprosecution.officeaction import response
    out.setdefault(response.ESTIMATE_LOW, set()).add("response.py")
    return out


def test_the_version_is_the_same_everywhere_and_the_changelog_has_it():
    toml = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    v = re.search(r'^version = "([^"]+)"', toml, re.M)[1]
    assert lexpile.__version__ == officeaction.__version__ == v
    assert re.search(rf"^## {re.escape(v)} \(", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)


def test_every_issue_code_the_source_raises_is_named_in_the_manual():
    doc = (ROOT / "docs" / "OFFICEACTION.md").read_text(encoding="utf-8")
    codes = _raised_codes()
    assert len(codes) > 120  # the extraction still finds the codes (it reads the source, not a list)
    for named in ("examiner-statement-not-in-action", "examiner-statement-unchecked", "examiner-page-off",
                  "position-not-in-record", "claim-recites-not-in-claim", "art-rejection-no-references",
                  "ownership-taken-as-given", "integrity-estimate-low", "unattributed"):
        assert named in codes or named == "unattributed", named
    missing = sorted(c for c in codes if f"`{c}`" not in doc)
    assert not missing, f"issue codes not named in docs/OFFICEACTION.md: {missing}"
    assert "`unattributed`" in doc  # the review's one tool note of its own

def test_no_backslash_inside_an_f_string_replacement_field():
    """Python 3.10 and 3.11 reject a backslash inside an f-string replacement field (0.3.1 shipped four such lines).
    Read by tokens, which needs Python 3.12 or later; on 3.10 and 3.11 importing the package is itself the check."""
    import io
    import sys
    import tokenize
    if sys.version_info < (3, 12):
        return
    found = []
    for f in sorted((ROOT / "src").rglob("*.py")):
        depth = 0
        for t in tokenize.generate_tokens(io.StringIO(f.read_text(encoding="utf-8-sig")).readline):
            name = tokenize.tok_name[t.type]
            if name == "FSTRING_START":
                depth += 1
            elif name == "FSTRING_END":
                depth -= 1
            elif depth and name != "FSTRING_MIDDLE" and "\\" in t.string:
                found.append((f.name, t.start[0]))
    assert not found, found
