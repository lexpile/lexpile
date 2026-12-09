"""MCP server so any model can draft inside an Lexpile document.

Run:  LEXPILE_HOME=./docs lexpile-mcp        (stdio transport)
"""

from __future__ import annotations

try:  # MCP Python SDK 2.x
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server

import os

from .ops import OpsError, Store, describe_pack

INSTRUCTIONS = """\
Lexpile documents are ordered lists of typed sentences. Draft by adding one sentence
object at a time. Rules:
- One statement per sentence. Split compound sentences into separate objects.
- Never put citations in `text`: cite through `support` links; the renderer formats them.
- Reasoning steps are separate inference objects: {id, conclusion, premises,
  side_premises?, scheme?}. An argument or conclusion sentence is linked to its premises by
  add_inference. A scheme must be one the pack declares (see list_types); use "default"
  only when none fits. Side premises are the conditions that make the step hold, such as
  "the reference, read as a whole, does not disclose X".
- Every type has requirements and a test for when it applies (see list_types). Fix the
  issues each call returns.
- If you cannot support a sentence or a step, do not bluff. Set its declaration to
  `needs_support`, or raise a doubt with add_doubt saying what is missing.
- A hypothesis ("even if ...") is a sentence declared `assumed`, inside a scope
  (add_scope). What is shown inside a scope may be cited only inside it, or by the
  inference that concludes the scope.
- Mark a support link `verified` only after mechanical checks (source exists, the citation
  names it, the locator exists, the quote matches). If a source cannot be found, the result
  is `unresolved`, not `failed`.
  Your own judgment that a source supports a sentence is `hunch`, never `confirmed`;
  only a human confirms. Record each such judgment with record_judgment.
- Only a human may accept a residual doubt. If you answer a doubt, a human still has to
  confirm the closure before filing.
- resolve_document runs the mechanical checks for you where source text or a lookup
  service is available. Prefer it to setting `verified` by hand.
- Start a response by declaring each thing it must answer with add_issue. Tag the sentence
  that disposes of each with `resolves`. Give sentences a `para` label to break paragraphs.
- Write each sentence so it reads correctly alone: name the thing, do not point at a neighbour
  with "this", "that" or "it".
- Each support link must support its sentence on its own. If two passages are needed together,
  give both links the same `group`. A link may carry its own `signal` ("See also", "Cf.").
- query_work_queue lists what still stands between the document and filing, in order.
"""

mcp = _Server("lexpile", instructions=INSTRUCTIONS)
_store: Store | None = None


def store() -> Store:
    global _store
    if _store is None:
        _store = Store()
    return _store


def _wrap(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except OpsError as e:
        return {"error": str(e)}


@mcp.tool()
def list_types(pack: str = "us-patent-prosecution") -> dict:
    """List a pack's sentence types and what each requires, its source kinds, its argument schemes
    (with the premises each needs and the questions to ask of it), and its map of situations
    (for each ground of rejection: what the examiner must show and which schemes answer it)."""
    return describe_pack(pack)


@mcp.tool()
def list_documents() -> list[str]:
    """List document ids in the store."""
    return store().list()


@mcp.tool()
def create_document(doc_id: str, title: str, pack: str = "us-patent-prosecution@0.3",
                    metadata: dict | None = None) -> dict:
    """Create an empty document bound to a pack."""
    return _wrap(store().create, doc_id, title, pack, metadata)


@mcp.tool()
def get_document(doc_id: str) -> dict:
    """Return the full document JSON."""
    return _wrap(store().get, doc_id)


@mcp.tool()
def add_section(doc_id: str, section_id: str, heading: str) -> dict:
    """Append a section heading."""
    return _wrap(store().add_section, doc_id, section_id, heading)


@mcp.tool()
def add_source(doc_id: str, source: dict) -> dict:
    """Register a source: {id, kind, citation, short?, uri?, version?}. Use {pin} in a case citation for the pinpoint."""
    return _wrap(store().add_source, doc_id, source)


@mcp.tool()
def add_sentence(doc_id: str, sentence: dict, after: str | None = None) -> list[dict] | dict:
    """Add a sentence {id, type, text, section?, support?, challenges?, declaration?, scope?,
    attributed_to?, attrs?, resolves?, para?, provenance?}. `attrs` holds values for attributes the type declares (see list_types). A support link is {source, locator?, quote?, quote_context?,
    whole_source?, search?, group?, signal?}.
    Returns the validation issues for that sentence (empty list = it meets its type's rules)."""
    return _wrap(store().add_sentence, doc_id, sentence, after)


@mcp.tool()
def update_sentence(doc_id: str, sentence_id: str, changes: dict) -> list[dict] | dict:
    """Change fields of a sentence (null removes a field). Returns its validation issues."""
    return _wrap(store().update_sentence, doc_id, sentence_id, changes)


@mcp.tool()
def add_inference(doc_id: str, inference: dict) -> list[dict] | dict:
    """Add a reasoning step {id, conclusion, premises: [sentence ids], side_premises?, scheme?,
    declaration?}.
    Returns issues for the inference and its conclusion."""
    return _wrap(store().add_inference, doc_id, inference)


@mcp.tool()
def update_inference(doc_id: str, inference_id: str, changes: dict) -> list[dict] | dict:
    """Change fields of an inference (null removes a field)."""
    return _wrap(store().update_inference, doc_id, inference_id, changes)


@mcp.tool()
def remove_inference(doc_id: str, inference_id: str) -> dict:
    """Remove an inference."""
    return _wrap(store().remove_inference, doc_id, inference_id)


@mcp.tool()
def remove_sentence(doc_id: str, sentence_id: str, force: bool = False) -> dict:
    """Remove a sentence. Refuses if an inference or challenge uses it, unless force=true."""
    return _wrap(store().remove_sentence, doc_id, sentence_id, force)


@mcp.tool()
def move_sentence(doc_id: str, sentence_id: str, after: str | None = None) -> dict:
    """Move a sentence to just after another (or to the start when after is null)."""
    return _wrap(store().move_sentence, doc_id, sentence_id, after)


@mcp.tool()
def set_verification(doc_id: str, sentence_id: str, support_index: int, status: str | None = None,
                     by: str | None = None, note: str | None = None, checks: dict | None = None) -> dict:
    """Record a check on one support link. `checks` holds the mechanical checks
    {exists, identity, locator, quote}, each pass | fail | na | unresolved; if status is omitted
    it is derived from them. Status: unchecked | unresolved | verified | failed | hunch | rejected.
    Models may set the mechanical statuses and hunch/rejected (judgment). Only humans confirm."""
    if status == "confirmed":
        return {"error": "only a human may mark support confirmed; use 'hunch' for your own judgment"}
    return _wrap(store().set_verification, doc_id, sentence_id, support_index, status, by, note, None, checks)


@mcp.tool()
def resolve_document(doc_id: str, recheck: bool = False) -> list[dict] | dict:
    """Run the mechanical checks (exists, identity, locator, quote) on the document's support
    links and record the results. Uses plain-text sources from the folder in LEXPILE_TEXTS
    (one <source id>.txt per source) and, if LEXPILE_COURTLISTENER=1, CourtListener for case
    citations. Links already judged are left alone unless recheck is true."""
    from .cli import build_resolvers
    resolvers = build_resolvers(os.environ.get("LEXPILE_TEXTS"), os.environ.get("LEXPILE_COURTLISTENER") == "1")
    if not resolvers:
        return {"error": "no resolvers configured: set LEXPILE_TEXTS and/or LEXPILE_COURTLISTENER=1"}
    return _wrap(store().resolve, doc_id, resolvers, recheck)


@mcp.tool()
def add_issue(doc_id: str, issue_id: str, title: str, ground: str | None = None,
              raised_by: list[str] | None = None) -> list[dict] | dict:
    """Declare something the document must answer, for example one ground of rejection:
    title "Claims 1-5, anticipation by Smith", ground "102" (a situation from list_types),
    raised_by the examiner-position sentences that state it. A conclusion or procedural sentence
    disposes of it by listing the issue id in its `resolves`. An issue nothing resolves blocks filing."""
    issue = {"id": issue_id, "title": title}
    if ground:
        issue["ground"] = ground
    if raised_by:
        issue["raised_by"] = raised_by
    return _wrap(store().add_issue, doc_id, issue)


@mcp.tool()
def add_scope(doc_id: str, scope: dict) -> list[dict] | dict:
    """Open a scope {id, assumptions: [sentence ids], conclusion?, label?} for reasoning under
    an assumption ("even if", arguments in the alternative). The assumptions must be sentences
    in the scope declared `assumed`; the conclusion sits outside it."""
    return _wrap(store().add_scope, doc_id, scope)


@mcp.tool()
def add_doubt(doc_id: str, doubt_id: str, target: dict, text: str, kind: str = "unspecified",
              raised_by: str = "model") -> dict:
    """Raise a doubt about a sentence, an inference, a support link or another doubt.
    target: {kind: sentence|inference|support|doubt, id, index? (support link number)}.
    kind: undermine (the support is inadequate) | undercut (the step does not follow) |
    rebut (the conclusion is contradicted) | unspecified. Use this instead of bluffing when
    something cannot be supported. An open doubt blocks filing."""
    return _wrap(store().add_doubt, doc_id, {
        "id": doubt_id, "target": target, "text": text, "kind": kind,
        "raised_by": {"kind": "model", "name": raised_by}})


@mcp.tool()
def update_doubt(doc_id: str, doubt_id: str, status: str, note: str | None = None,
                 sentences: list[str] | None = None, by: str = "model") -> dict:
    """Move a doubt: open | sustained (it is right, the document must change) | refuted (answered:
    give a note or the answering sentence ids) | addressed (fixed: give a note).
    Only a human may mark a doubt accepted, and a human must confirm any closure before filing."""
    if status == "accepted":
        return {"error": "only a human may accept a residual doubt"}
    return _wrap(store().update_doubt, doc_id, doubt_id, status, {"kind": "model", "name": by}, note, sentences)


@mcp.tool()
def record_judgment(doc_id: str, target: dict, answer: str, by: str, shown: str | None = None,
                    span: str | None = None, flag: bool | None = None,
                    prompt_version: str | None = None) -> dict:
    """Log one judgment about a support link, inference or sentence: what passage was shown,
    what was answered, the supporting span if one was found, and whether it raises a flag."""
    j = {"target": target, "by": {"kind": "model", "name": by}, "answer": answer}
    for k, v in (("shown", shown), ("span", span), ("flag", flag), ("prompt_version", prompt_version)):
        if v is not None:
            j[k] = v
    return _wrap(store().record_judgment, doc_id, j)


@mcp.tool()
def query_work_queue(doc_id: str) -> list[dict] | dict:
    """What still stands between this document and filing, premises before conclusions."""
    return _wrap(store().query, doc_id, "work-queue")


@mcp.tool()
def query_status(doc_id: str, sentence_id: str) -> dict:
    """A sentence's own state and the weakest state among everything it rests on."""
    return _wrap(store().query, doc_id, "status", sentence_id)


@mcp.tool()
def query_basis(doc_id: str, sentence_id: str) -> dict:
    """Every support link, assumption and open gap a sentence ultimately rests on, one set per
    independent line of argument."""
    return _wrap(store().query, doc_id, "basis", sentence_id)


@mcp.tool()
def query_errata(doc_id: str, source_id: str) -> dict:
    """If this source turned out to be wrong: which sentences fall, and which are only weakened."""
    return _wrap(store().query, doc_id, "errata", source_id)


@mcp.tool()
def check_document(doc_id: str, level: str = "draft") -> dict:
    """Validate at a level: draft (structure), review (all support verified), file (all support
    confirmed by a human, no open doubts, no declared gaps)."""
    return _wrap(store().check, doc_id, level)


@mcp.tool()
def render_document(doc_id: str, mode: str = "filing") -> str | dict:
    """Render to Markdown: 'filing' (prose with generated citations), 'audit' (everything, with issues)
    or 'record' (the verification record: checks and confirmations per citation, doubts, issues)."""
    return _wrap(store().render, doc_id, mode)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
