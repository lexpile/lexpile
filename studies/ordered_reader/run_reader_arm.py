import hashlib
import json
from pathlib import Path
import sys

import run_reader_annotations as codex

sys.path.insert(0, str(codex.ROOT / "src"))
from lexpile.patentprosecution.officeaction import adapters, judge
from lexpile.patentprosecution.officeaction.model import Matter
from lexpile.patentprosecution.officeaction.review import review
from lexpile.patentprosecution.officeaction.review_cli import read_reply

OUT = codex.RUN / "reader-arm"
OUT.mkdir(exist_ok=False)
sources = json.loads((codex.RUN / "annotation-manifest.json").read_text(encoding="utf-8"))["sources"]
plans = []
labels = {}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def refuse_judge(*args, **kwargs):
    raise RuntimeError("Reader pilot disables judges")

for case in codex.CASES:
    example = codex.ROOT / "examples" / f"real_{case}"
    reply = example / "record" / "reply-rem-3.txt"
    assert sha(reply.read_bytes()) == sources[str(reply)]
    label = codex.RUN / f"{case}-reference.labels.json"
    labels[case] = sha(label.read_bytes())
    matter = Matter.from_json(example / "matter.json")
    prompts = []
    def capture(prompt):
        prompts.append(prompt)
        return []
    judge.use_judge(refuse_judge, strict=False)
    judge.use_record(matter.record)
    review(read_reply(str(reply)), matter, capture, name=reply.name)
    plans.extend((f"{case}-section-{i}", prompt) for i, prompt in enumerate(prompts, 1))

(OUT / "freeze.json").write_text(json.dumps({
    "reference_sha256": labels, "model": codex.MODEL, "effort": "medium",
    "call_cap": len(plans), "concurrency": 1, "prompts": {key: sha(p.encode()) for key, p in plans},
}, indent=2), encoding="utf-8")
codex.RUN = OUT
for name, prompt in plans:
    try:
        response = codex.invoke(name, adapters.READER_SYSTEM + "\n\n" + prompt)
        adapters.parse_items(json.dumps(response))
    except (ValueError, RuntimeError, IndexError) as error:
        (OUT / f"{name}.failure.txt").write_text(str(error), encoding="utf-8")
        stderr = (OUT / f"{name}.stderr.txt").read_text(encoding="utf-8", errors="replace").lower()
        if any(token in stderr for token in ("rate limit", "usage limit", "quota")):
            break

