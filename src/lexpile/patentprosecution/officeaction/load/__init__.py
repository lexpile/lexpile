"""Load a composite pipeline run (a captured office action case pack) into a matter.json.

    from lexpile.patentprosecution.officeaction.load import load_run
    built = load_run(r"<pipeline runs>/19082775-...", "examples/real_19082775")
    m = Matter.from_json("examples/real_19082775/matter.json")

or ``python -m lexpile.patentprosecution.officeaction.load <run dir> <out dir> [--reading FILE]``.

Structured fields come from the pack by code. Prose in the action (reason to
combine, same-grounds claims, non-art issues, concessions, Response to
Arguments) comes from a reading: a saved ``action.reading.json`` or a
``reader=`` callable asked narrow questions. Code holds every quotation in a
reading to the action's words and every element to the claim's words.
"""
from .build import Built, load_run
from .pack import read_pack, split_claims
from .passages import reference_passages, spec_passages
from .reading import hold, question, read_action

__all__ = ["Built", "hold", "load_run", "question", "read_action", "read_pack", "reference_passages",
           "spec_passages", "split_claims"]
