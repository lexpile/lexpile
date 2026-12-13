"""Score frozen reader pilot A. Adjudication is indexed by 1-based JSON row."""
from pathlib import Path
import itertools
import json
import re

RUN = Path(__file__).resolve().parent / "reader-pilot-run"

# Rows are section, reader record, and reference IDs with full proposition/citation match.
# The reader need not use a particular kind if its proposition and citation are recoverable
# from the extracted payload. The verbatim source field alone is not a prediction.
MATCHES = {
    "18449618": {
        (1, 3): [2], (1, 12): [12, 13, 14, 15],
    },
    "18646573": {
        (1, 13): [3, 4], (1, 14): [10], (2, 7): [16],
        (2, 8): [17, 18, 19, 20], (2, 9): [21, 22], (2, 10): [23, 24, 25],
        (2, 14): [26],
    },
    "18695072": {
        (1, 7): [22, 23, 24, 25, 26], (1, 8): [27, 28, 29],
        (1, 14): [35, 36], (1, 15): [37, 38, 39, 40, 41, 42, 43],
        (1, 18): [45, 46, 47, 48], (1, 20): [50, 51, 52, 53, 54],
        (1, 22): [55], (1, 23): [56, 57, 58, 59],
        (2, 3): [61, 62, 63], (2, 4): [64, 65, 66], (2, 5): [67, 68, 69],
        (2, 6): [70], (2, 7): [71], (2, 9): [72], (2, 10): [73, 74, 75, 76],
        (2, 11): [77], (2, 12): [78, 79, 80], (2, 13): [81], (2, 14): [82, 83],
        (2, 16): list(range(84, 96)), (2, 20): [103, 104], (2, 22): [108],
    },
    "18746849": {
        (1, 18): [9], (1, 19): [10, 11, 12], (1, 20): [16], (1, 26): [19, 20],
        (1, 27): [23, 24, 25], (1, 28): [26], (1, 30): [29, 30],
        (1, 33): [32], (1, 37): [34, 35, 36, 37], (1, 38): [38, 39, 40, 41, 42],
        (1, 39): [43, 44, 45], (1, 40): [47, 48], (1, 41): [50],
        (1, 43): [52, 53], (1, 44): [55], (1, 45): [56, 57, 58],
        (1, 46): [59], (1, 47): [63], (1, 57): [66],
    },
    "18792139": {
        (3, 8): [9], (3, 9): [10], (3, 10): [11, 12, 13, 14, 15],
        (3, 11): [16, 17], (3, 12): [18, 19, 20], (3, 14): [21],
        (3, 15): [22, 23, 24, 25, 26, 27], (3, 18): [28], (3, 19): [29], (3, 20): [30],
    },
}
# Citation or factual scope mismatch. ID points to the corresponding reference
# proposition where available. A list of bare support pinpoints is a bundled
# misattribution for the extracted proposition, not 15 invented propositions.
MISMATCHES = {
    "18449618": {},
    "18646573": {},
    "18695072": {(1, 8): [6], (2, 20): [102]},
    "18746849": {(1, 17): [8], (1, 21): [17], (1, 22): [18], (1, 29): [28],
                 (1, 34): [33]},
    "18792139": {},
}
# Unlisted checkable extractions are genuine precision disagreements against a
# frozen reference, but are not evidence the reader fabricated them. List each
# atomic assertion (ordinal) for the original payload.
UNLISTED = {
    "18449618": {(2, 3): 1},
    "18646573": {},
    "18695072": {},
    "18746849": {(1, 11): 3, (1, 13): 3, (1, 51): 3},
    "18792139": {(3, 6): 3},
}


# The semantic payload contains the assertion, but the cited source/pinpoint
# is missing or misassigned. These are a deliberately narrow relaxed match
# diagnostic, including citation/scope mismatches already in the FP count.
SPAN_ONLY = {
    "18449618": [],
    "18646573": [5, 6, 7, 8, 9],
    "18695072": [102],
    "18746849": [8, 17, 18, 21, 22, 27, 28, 33, 46, 49, 51, 54, 60, 61, 62],
    "18792139": [],
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rate(numerator, denominator):
    return numerator / denominator if denominator else None


def aggregate(rows):
    tp, fp, fn = (sum(row[key] for row in rows) for key in ("tp", "fp", "fn"))
    return {"tp": tp, "fp": fp, "fn": fn, "precision": rate(tp, tp + fp),
            "recall": rate(tp, tp + fn)}


def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", s.casefold()))


def score():
    reply_counts = {}
    audit = {}
    for case, matched in MATCHES.items():
        labels = load(RUN / f"{case}-reference.labels.json")
        prompts = [
            path.read_text(encoding="utf-8-sig").split("\nDRAFT:\n")[-1]
            for path in (RUN / "reader-arm").glob(f"{case}-section-*.prompt.txt")
        ]
        exposed_text = " ".join(f" {norm(prompt)} " for prompt in prompts)
        loose_exposure = [
            row for row, item in enumerate(labels, 1)
            if f" {norm(item['assertion'])} " not in exposed_text
        ]
        # One OCR token is glued to the next word. The proposition is in DRAFT.
        assert loose_exposure == ([20] if case == "18792139" else [])
        match_ids = list(itertools.chain.from_iterable(matched.values()))
        assert len(match_ids) == len(set(match_ids))
        assert all(1 <= row <= len(labels) for row in match_ids)
        for section, record in matched.keys() | MISMATCHES[case].keys() | UNLISTED[case].keys():
            rows = load(RUN / "reader-arm" / f"{case}-section-{section}.labels.json")
            assert 1 <= record <= len(rows)
        mismatches = sum(len(ids) for ids in MISMATCHES[case].values())
        unlisted = sum(UNLISTED[case].values())
        tp = len(match_ids)
        counts = {"tp": tp, "fp": mismatches + unlisted, "fn": len(labels) - tp}
        reply_counts[case] = {
            **aggregate([counts]), "reference_rows": len(labels),
            "citation_or_scope_mismatches": mismatches, "unlisted_predictions": unlisted,
        }
        audit[case] = {
            "exact_matches": {f"{s}:{r}": ids for (s, r), ids in matched.items()},
            "citation_or_scope_mismatches": {f"{s}:{r}": ids for (s, r), ids in MISMATCHES[case].items()},
            "unlisted_prediction_counts": {f"{s}:{r}": count for (s, r), count in UNLISTED[case].items()},
            "span_and_proposition_only_rows": SPAN_ONLY[case],
            "unmatched_reference_rows": sorted(set(range(1, len(labels)+1)) - set(match_ids)),
            "exposure_recovered_with_ocr_normalization": loose_exposure,
        }
    rows = list(reply_counts.values())
    pooled = aggregate(rows)
    # Five reply clusters: enumerate the resampling distribution exactly (5^5).
    bootstrap = [aggregate(sample) for sample in itertools.product(rows, repeat=len(rows))]
    leave_one_out = [aggregate(rows[:i] + rows[i + 1:]) for i in range(len(rows))]
    for metric in ("precision", "recall"):
        ordered = sorted(row[metric] for row in bootstrap if row[metric] is not None)
        pooled[f"{metric}_cluster_95"] = [
            ordered[int((len(ordered) - 1) * q)] for q in (0.025, 0.975)
        ]
        ranks = [row[metric] for row in leave_one_out if row[metric] is not None]
        pooled[f"{metric}_leave_one_out"] = [min(ranks), max(ranks)]
    pooled["span_and_proposition_recall"] = rate(pooled["tp"] + sum(map(len, SPAN_ONLY.values())), pooled["tp"] + pooled["fn"])
    return {"pooled": pooled, "per_reply": reply_counts, "audit": audit}


if __name__ == "__main__":
    result = score()
    (RUN / "scored-reader-pilot.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "audit"}, indent=2))


