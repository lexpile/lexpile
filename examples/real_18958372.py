"""A first try at fitting a real final office action into the format.

Read the caveats in real_18958372/matter.json first: the action was read from a
third-party copy, and the claim elements are paraphrases, not claim wording.
This file tests the shape of the record. It is not a response anyone should file.

    python examples/real_18958372.py
"""
from pathlib import Path

from lexpile.patentprosecution.officeaction import Absent, Matter, MissingLimitation, lenient, table

m = Matter.from_json(Path(__file__).parent / "real_18958372" / "matter.json")
martin, krug = m.references["martin"], m.references["krug"]
rej = m.rejection("rej-103")
valve = m.claims[1].element("suction port valve")

with lenient():
    # The examiner concedes Martin lacks the valve (acknowledged_missing), so only Krug needs an Absent.
    no_valve_krug = Absent(krug, "a one-way valve between a suction line and a crankcase chamber")


def reargue(r):
    """Argue again that the combination lacks the suction port valve."""
    r.attack(rej, MissingLimitation(valve, [no_valve_krug]))


# The pull-ups come from the record: claims 3 and 14 are objected to as allowable.
pull_ups = m.pull_up_options()
strategies = [reargue]

if __name__ == "__main__":
    print("audit of the action:", [str(i) for i in m.audit()] or "nothing flagged")
    print("allowable claims:", m.allowable())
    responses = [m.respond(s) for s in strategies] + pull_ups
    print(table(responses))
    for resp in responses:
        print()
        print(resp.listing())
        print(resp.check())
