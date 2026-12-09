"""Try several approaches to the same office action and compare them.

Each strategy is a few lines over the same facts. Run it:

    python examples/hinge_explore.py
"""
from lexpile.patentprosecution.officeaction import (Absent, ByAmendment, DefeatsReference, MissingElement, MissingLimitation,
                     NoRationale, table)

from hinge_response import hinge, jones, lifts_off, m, no_hinge, purpose, rej102, rej103, retained, smith

axis = m.claims[3].element("pivot axis")
support = m.spec.cite("defines a pivot axis A that runs parallel to the rear edge 18", "[0041]")
no_axis_smith = Absent(smith, "a hinge that defines a pivot axis", terms=("pivot axis",))
no_axis_jones = Absent(jones, "a hinge that defines a pivot axis parallel to a rear edge", terms=("pivot axis",))


def argue(r):
    """Dispute both rejections without amending."""
    r.attack(rej102, MissingElement(hinge, no_hinge))
    r.attack(rej103, DefeatsReference(purpose, lifts_off, retained))


def amend_only(r):
    """Pull claim 3 up into claim 1 and rely on the amendment alone."""
    a = r.amend(1, incorporate=3, support=support)
    r.attack(rej102, ByAmendment(a, absent=[no_axis_smith]))
    r.attack(rej103, ByAmendment(a, absent=[no_axis_smith, no_axis_jones]))


def amend_and_argue(r):
    """Pull claim 3 up, then answer the rejection that was applied to claim 3."""
    a = r.amend(1, incorporate=3, support=support)
    r.attack(rej102, ByAmendment(a, absent=[no_axis_smith]))
    r.attack(rej103, DefeatsReference(purpose, lifts_off, retained))


def one_reference(r):
    """Answer the combination by attacking Smith alone."""
    r.attack(rej102, MissingElement(hinge, no_hinge))
    r.attack(rej103, MissingLimitation(axis, [no_axis_smith]))


def bare_assertion(r):
    """Answer the combination with attorney argument only."""
    r.attack(rej102, MissingElement(hinge, no_hinge))
    r.attack(rej103, NoRationale("it gives no reason a skilled person would give up a removable lid"))


strategies = [argue, amend_only, amend_and_argue, one_reference, bare_assertion]

if __name__ == "__main__":
    responses = [m.respond(s) for s in strategies]
    print(table(responses))
    for resp in responses:
        print()
        print(resp.listing())
        print(resp.check())
