"""Lane-local ordered-sentence adapter for the Lexpile review reader."""
from dataclasses import dataclass
import json
import re
from typing import Callable

from lexpile.patentprosecution.officeaction.exegize import sentences

KINDS = frozenset({"teaches", "absent", "asserted", "recites", "filed", "authority",
                   "inference", "attack", "amend", "boilerplate", "unmapped", "unplaced"})
DISPOSITIONS = frozenset({"mapped", "boilerplate", "unmapped"})
INSTRUCTIONS = """
Use the ordered sentence list below as the draft. Read neighboring sentences together.
Return a single JSON array of two types of rows:
- {"type":"sentence","id":"s001","disposition":"mapped","objects":["o1"],"why":"brief role"}
  Return exactly one for every input ID, in input order. Use "mapped" for content represented
  by one or more Lexpile objects, "boilerplate" for non-argument text and "unmapped" when you
  cannot represent the content. For boilerplate and unmapped give an empty objects list and
  a reason. Classify headings as boilerplate but use them to understand nearby sentences.
- {"type":"object","id":"o1","item":{"kind":"teaches","id":"f1", ...}}
  Give each object row a unique o-ID used in the sentence rows. The nested item follows the
  Lexpile item specification above, with its normal internal IDs and references. Leave out
  source: code will supply it from the linked sentence IDs. Include all relevant Lexpile
  objects, even if several belong to a sentence or span several sentences. Link an argument
  conclusion to its attack/inference, and linked supporting sentences to their fact objects.
  Emit sentence rows first, then object rows in dependency order. Preserve mistakes in the
  original and preserve attributions, quotations and citations. Do not use tools.
""".strip()


@dataclass(frozen=True)
class Sentence:
    id: str
    text: str
    start: int
    end: int


def sentence_inventory(text: str) -> list[Sentence]:
    """Apply the existing splitter, mapping its normalized sentences back to input offsets."""
    units = []
    cursor = 0
    for index, unit in enumerate(sentences(text), 1):
        match = re.match(r"\s*(" + r"\s+".join(map(re.escape, unit.split())) + ")", text[cursor:])
        if match is None:
            raise ValueError(f"Sentence {index} cannot be aligned with the input")
        start, end = (cursor + offset for offset in match.span(1))
        units.append(Sentence(f"s{index:03}", text[start:end], start, end))
        cursor = end
    if text[cursor:].strip():
        raise ValueError("Sentence inventory left non-whitespace text uncovered")
    return units


def ordered_prompt(prompt: str) -> tuple[list[Sentence], str]:
    prefix, separator, body = prompt.partition("\nDRAFT:\n")
    if not separator:
        raise ValueError("Reader prompt has no DRAFT section")
    units = sentence_inventory(body)
    original_intro = "Read the draft below into items. Return a JSON list. Account for every sentence."
    prefix = prefix.replace(original_intro, "Read the ordered draft into Lexpile items and account for each sentence ID.", 1)
    listing = [{"id": unit.id, "text": unit.text} for unit in units]
    return units, f"{prefix}\n\n{INSTRUCTIONS}\n\nORDERED DRAFT:\n{json.dumps(listing, ensure_ascii=False, indent=2)}"


def decode(units: list[Sentence], rows: list[dict]) -> tuple[list[dict], dict]:
    unit_ids = {unit.id for unit in units}
    dispositions = {}
    objects = {}
    links = {}
    issues = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            issues.append("Row lacks an ID")
            continue
        identifier = row["id"]
        if row.get("type") == "sentence":
            disposition, references, reason = (row.get(key) for key in ("disposition", "objects", "why"))
            if identifier not in unit_ids or identifier in dispositions:
                issues.append(f"Unknown or repeated sentence {identifier}")
            elif (not isinstance(disposition, str) or disposition not in DISPOSITIONS
                  or not isinstance(references, list) or any(not isinstance(ref, str) for ref in references)
                  or len(references) != len(set(references))
                  or bool(references) != (disposition == "mapped")
                  or not isinstance(reason, str) or not reason.strip()):
                issues.append(f"Invalid disposition for {identifier}")
            else:
                dispositions[identifier] = row
        elif row.get("type") == "object":
            item = row.get("item")
            if (identifier in objects or not isinstance(item, dict)
                    or not isinstance(item.get("kind"), str)
                    or item["kind"] not in KINDS - {"boilerplate", "unmapped"}):
                issues.append(f"Invalid or repeated object {identifier}")
            else:
                objects[identifier] = item
        else:
            issues.append(f"Unknown row type for {identifier}")

    missing = [unit.id for unit in units if unit.id not in dispositions]
    if missing:
        issues.append(f"Missing dispositions: {', '.join(missing)}")
    items = []
    for unit in units:
        row = dispositions.get(unit.id)
        if row is None:
            continue
        unknown = [identifier for identifier in row["objects"] if identifier not in objects]
        if unknown:
            issues.append(f"{unit.id} links to unknown objects: {', '.join(unknown)}")
        if row["disposition"] == "mapped":
            for identifier in row["objects"]:
                links.setdefault(identifier, []).append(unit.text)
        else:
            items.append({"kind": row["disposition"], "source": unit.text, "why": row["why"]})
    for identifier, item in objects.items():
        if identifier not in links:
            issues.append(f"Object {identifier} has no linked sentence")
        else:
            items.append({**item, "source": " ".join(links[identifier])})
    return items, {"expected": len(units), "accounted": len(dispositions), "missing": missing,
                   "mapped": sum(row["disposition"] == "mapped" for row in dispositions.values()),
                   "boilerplate": sum(row["disposition"] == "boilerplate" for row in dispositions.values()),
                   "unmapped": sum(row["disposition"] == "unmapped" for row in dispositions.values()),
                   "issues": issues}


class OrderedReader:
    """Reader callback compatible with review() and exegize()."""
    def __init__(self, read: Callable[[str], list[dict]]):
        self.read = read

    def __call__(self, prompt: str) -> list[dict]:
        units, request = ordered_prompt(prompt)
        items, audit = decode(units, self.read(request))
        if audit["issues"]:
            raise ValueError("; ".join(audit["issues"]))
        return items

