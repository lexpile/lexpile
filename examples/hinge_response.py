"""A response to an office action, written as a program. This file is the document.

Fictional application, references and office action. Run it:

    python examples/hinge_response.py

If a quotation is not where it is cited, or the response leaves a rejection
standing, the run stops with an error and nothing is produced.
"""
import json
import os
from pathlib import Path

from lexpile.patentprosecution.officeaction import Absent, DefeatsReference, Matter, MissingElement, Teaches, prose

HERE = Path(__file__).parent
m = Matter.from_json(HERE / "hinge" / "matter.json")
smith, jones = m.references["smith"], m.references["jones"]
rej102, rej103 = m.rejection("rej-102"), m.rejection("rej-103")
hinge = m.claims[1].element("hinge")

# ---- facts about the record: each is checked once, here, and reused below
no_hinge = Absent(smith, "any hinge or other pivotal coupling between the lid and the base",
                  terms=("hinge", "pivot", "rotat", "swing"))
lifts_off = Teaches(smith.cite("the lid 14 is lifted off the base 10 for cleaning", "5:3-8"),
                    "Smith's lid is lifted off the base for cleaning")
retained = Teaches(jones.cite("the cover 12 cannot be separated from the tray 8", "[0034]"),
                   "In Jones, the cover cannot be separated from the tray once it is mounted on the rod")
# Smith's own statement of its purpose: the premise DefeatsReference needs (added 8 Dec 2026, with the
# sentence at Smith 1:5-9, after a real judge panel found the argument had no purpose premise).
purpose = Teaches(smith.cite("a container whose lid can be removed entirely, so that the lid and the base can be "
                             "washed separately", "1:5-9"),
                  "Smith states that its object is a container whose lid can be removed entirely, so that the lid "
                  "and the base can be washed separately")

# ---- the response
r = m.respond(name="argue")
r.attack(rej102, MissingElement(hinge, no_hinge))
r.attack(rej103, DefeatsReference(purpose, lifts_off, retained))

if __name__ == "__main__":
    print(r.check())
    out = HERE / "hinge" / "argue.lexpile.json"
    out.write_text(json.dumps(r.compile(), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nwrote {out.name}")
    (HERE / "hinge" / "argue.txt").write_text(prose(r), encoding="utf-8")
    print("wrote argue.txt")

    # The certificate records what was checked and what was not. It is written at the "draft" level, where
    # this example compiles. At the "file" level it does not pass, by design: no judge is installed here and
    # nobody has confirmed that the office action was read correctly. That report is printed last.
    cert = HERE / "hinge" / "argue.certificate.json"
    cert.write_text(json.dumps(r.certificate("draft", program=os.path.relpath(__file__)), indent=2, ensure_ascii=False),
                    encoding="utf-8")
    print(f"wrote {cert.name}\n")
    print(r.check("file"))
