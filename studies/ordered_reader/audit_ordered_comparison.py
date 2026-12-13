import json
from pathlib import Path
import score_ordered_comparison as scorer

CORRECTIONS = {
    "packet-3-1": [*range(1, 6), 24, 25, *range(37, 43), *range(47, 70)],
    "packet-3-2": [*range(19, 24), *range(35, 41), *range(48, 98)],
    "packet-4-2": [3, 4, 5, 6, 7, 21, 23, 25, 26, 33, 44, 48],
}


def main():
    _, packets, references = scorer.prepare()
    per_case = {case: {} for case in references}
    changes = {}
    for name, (case, arm, items) in packets.items():
        labels = scorer.load(scorer.ROOT / f"{case}-reference.labels.json")
        rows = scorer.load(scorer.OUT / f"{name}.labels.json")
        for index in CORRECTIONS.get(name, []):
            row = rows[index - 1]
            assert row["type"] == "citation_mismatch"
            assert type(row["ref"]) is int and not labels[row["ref"] - 1]["pinpoint"]
            changes.setdefault(name, []).append({"row": index, "reference": row["ref"], "item": row["item"]})
            row["type"] = "match"
        result = scorer.score(rows, items, references[case][0])
        assert not result["invalid_rows"], (name, result["invalid_rows"])
        per_case[case][arm] = result
    summary = scorer.summarize(per_case)
    summary["changes"] = changes
    summary["scope"] = ("Post hoc sensitivity correction for confirmed source/proposition matches "
                        "wrongly rejected for absent pinpoints where the reference has no pinpoint.")
    (scorer.OUT / "null-pinpoint-sensitivity.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({"pooled": summary["pooled"], "paired_reply_cluster_95": summary["paired_reply_cluster_95"]}, indent=2))


if __name__ == "__main__":
    main()
