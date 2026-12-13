"""Recount study A (reader pilot, ordered reader, paired scoring, post hoc audit) from the released files.

Run from anywhere after unzipping answers.zip in the study folder:

    python -B verify/recount.py

No model calls and no network. Writes nothing unless --rows PATH is given, in which case it writes the
post hoc reclassification rows as a TSV. It needs the repository's src/ (for the reader system text and the
sentence splitter) and examples/ (for the reply source hashes); both are found from the study folder.
Exit status 1 if any check fails.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1]
REPO = STUDY.parents[1]
RUN = STUDY / "reader-pilot-run"
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(STUDY))

from lexpile.patentprosecution.officeaction import adapters  # noqa: E402
from ordered_reader import decode, ordered_prompt  # noqa: E402
import run_reader_annotations as codex  # noqa: E402
import score_reader_pilot  # noqa: E402
import score_ordered_comparison as scorer  # noqa: E402
import audit_ordered_comparison as audit  # noqa: E402
import run_ordered_reader  # noqa: E402  (imports only; main() is not called)

CHECKS = []


def sha(data):
    return hashlib.sha256(data).hexdigest()


def lf(path):
    # The runners saved prompt.txt with Windows newline translation (CRLF); the frozen hash is of the LF text
    # that was sent on stdin. Compare after turning CRLF back into LF.
    return Path(path).read_bytes().replace(b"\r\n", b"\n")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def check(name, recount, reported, source, known=None):
    ok = recount == reported
    if not ok and known:
        ok = "known"
        source = f"{source}; KNOWN DEVIATION: {known}"
    CHECKS.append((name, recount, reported, source, ok))


def freezes():
    manifest = load(RUN / "annotation-manifest.json")
    check("annotation plan sha256", sha((STUDY / "PLAN-READER-PILOT.md").read_bytes()), manifest["plan_sha256"],
          "reader-pilot-run/annotation-manifest.json")
    for key, digest in manifest["sources"].items():
        case = re.search(r"real_(\d+)", key)[1]
        public = REPO / "examples" / f"real_{case}" / "record" / "reply-rem-3.txt"
        check(f"reply source sha256 {case} (repo examples/)", sha(public.read_bytes()), digest,
              "reader-pilot-run/annotation-manifest.json")
    base = load(RUN / "reader-arm" / "freeze.json")
    for case, digest in base["reference_sha256"].items():
        check(f"reference labels sha256 {case}", sha((RUN / f"{case}-reference.labels.json").read_bytes()), digest,
              "reader-pilot-run/reader-arm/freeze.json")
    stem = adapters.READER_SYSTEM + "\n\n"
    baseline_prompts = {}
    for key, digest in base["prompts"].items():
        full = (RUN / "reader-arm" / f"{key}.prompt.txt").read_text(encoding="utf-8")
        check(f"baseline prompt starts with READER_SYSTEM {key}", full.startswith(stem), True, "src adapters.READER_SYSTEM")
        baseline_prompts[key] = full[len(stem):]
        check(f"baseline prompt sha256 {key}", sha(baseline_prompts[key].encode()), digest,
              "reader-pilot-run/reader-arm/freeze.json")
    ordered = load(RUN / "ordered-reader-arm" / "freeze.json")
    check("ordered freeze reference hashes equal baseline freeze", ordered["reference_sha256"], base["reference_sha256"],
          "ordered-reader-arm/freeze.json")
    for name, digest in ordered["files"].items():
        known = ("the runner's judge stub was edited after extraction (raise -> return None) and both arms were "
                 "replayed offline; the launch version is not retained") if name == "run_ordered_reader.py" else None
        check(f"ordered freeze file {name}", sha((STUDY / name).read_bytes()), digest, "ordered-reader-arm/freeze.json",
              known)
    units = {}
    for key, digest in ordered["prompt_sha256"].items():
        found_units, request = ordered_prompt(baseline_prompts[key])
        units[key] = found_units
        request = run_ordered_reader.SYSTEM + "\n\n" + request
        check(f"ordered prompt regenerated from baseline prompt {key}", sha(request.encode()), digest,
              "ordered-reader-arm/freeze.json")
        check(f"ordered prompt file {key} (CRLF read as LF)", sha(lf(RUN / "ordered-reader-arm" / f"{key}.prompt.txt")),
              digest, "ordered-reader-arm/freeze.json")
    paired = load(RUN / "paired-scoring" / "freeze.json")
    check("paired runner sha256", sha((STUDY / "score_ordered_comparison.py").read_bytes()), paired["runner_sha256"],
          "paired-scoring/freeze.json")
    check("paired plan sha256", sha((STUDY / "PLAN-ORDERED-READER-SCORING.md").read_bytes()), paired["plan_sha256"],
          "paired-scoring/freeze.json")
    tasks, packets, refs = scorer.prepare()
    check("paired reference counts and hashes", {k: list(v) for k, v in refs.items()}, paired["refs"],
          "paired-scoring/freeze.json")
    for name, digest in paired["prompt_sha256"].items():
        check(f"paired packet regenerated {name}", sha(tasks[name].encode()), digest, "paired-scoring/freeze.json")
        check(f"paired packet file {name} (CRLF read as LF)", sha(lf(RUN / "paired-scoring" / f"{name}.prompt.txt")),
              digest, "paired-scoring/freeze.json")
    return baseline_prompts, units, packets, refs


def structural(units):
    coverage = load(RUN / "ordered-reader-arm" / "coverage.json")
    baseline_cov = load(RUN / "ordered-reader-arm" / "baseline-coverage.json")
    totals = {"units": 0, "accounted": 0, "mapped": 0, "boilerplate": 0, "unmapped": 0, "issues": 0}
    baseline_accounted = 0
    for key, found in units.items():
        rows = load(RUN / "ordered-reader-arm" / f"{key}.labels.json")
        _, result = decode(found, rows)
        totals["units"] += len(found)
        totals["accounted"] += result["accounted"]
        for k in ("mapped", "boilerplate", "unmapped"):
            totals[k] += result[k]
        totals["issues"] += len(result["issues"])
        recorded = coverage[key]
        check(f"ordered dispositions {key}", {k: result[k] for k in ("expected", "accounted", "mapped", "boilerplate", "unmapped")},
              {k: recorded[k] for k in ("expected", "accounted", "mapped", "boilerplate", "unmapped")},
              "ordered-reader-arm/coverage.json")
        # Existing source-text matching rule: a unit counts as accounted for if its whitespace-normalized text
        # occurs inside the source field of some baseline reader record. (The script that wrote
        # baseline-coverage.json is not in the lane; this rule reproduces its lists exactly.)
        sources = [" ".join(str(x.get("source", "")).split()) for x in load(RUN / "reader-arm" / f"{key}.labels.json")
                   if isinstance(x, dict)]
        missing = [u.id for u in found if not any(" ".join(u.text.split()) in s for s in sources)]
        check(f"baseline missing units {key}", missing, baseline_cov[key]["missing"], "ordered-reader-arm/baseline-coverage.json")
        baseline_accounted += len(found) - len(missing)
    check("A structural: sentence units presented to ordered reader", totals["units"], 225, "REPORT.md; paper")
    check("A structural: units with a valid disposition", totals["accounted"], 225, "REPORT.md; paper")
    check("A structural: mapped", totals["mapped"], 120, "REPORT.md; paper")
    check("A structural: boilerplate", totals["boilerplate"], 103, "REPORT.md; paper")
    check("A structural: unmapped", totals["unmapped"], 2, "REPORT.md; paper")
    check("A structural: decode issues", totals["issues"], 0, "REPORT.md (all outputs valid)")
    check("A structural: baseline units accounted by source-text matching", baseline_accounted, 176, "REPORT.md; paper")


def review_replay():
    pipeline = load(RUN / "ordered-reader-arm" / "pipeline.json")
    sums = {arm: {"sentences": 0, "exact": 0, "defect": 0, "unread": 0, "findings_defects": 0} for arm in ("baseline", "ordered")}
    for key, value in pipeline.items():
        arm = key.split("-")[1]
        report = value["report"]
        m = re.search(r"sentences (\d+): exact (\d+), supported (\d+), defect (\d+), not-checked (\d+), boilerplate (\d+), unread (\d+)", report)
        sums[arm]["sentences"] += int(m[1])
        sums[arm]["exact"] += int(m[2])
        sums[arm]["defect"] += int(m[4])
        sums[arm]["unread"] += int(m[7])
        sums[arm]["findings_defects"] += int(re.search(r"findings: (\d+) integrity defects", report)[1])
    check("A replay: review-level sentence units (baseline arm)", sums["baseline"]["sentences"], 229, "REPORT.md")
    check("A replay: review-level sentence units (ordered arm)", sums["ordered"]["sentences"], 229, "REPORT.md")
    check("A replay: unread units baseline", sums["baseline"]["unread"], 143, "REPORT.md")
    check("A replay: unread units ordered", sums["ordered"]["unread"], 117, "REPORT.md")
    check("A replay: exact units baseline", sums["baseline"]["exact"], 11, "REPORT.md")
    check("A replay: exact units ordered", sums["ordered"]["exact"], 20, "REPORT.md")
    check("A replay: defect sentences baseline (COVERAGE line)", sums["baseline"]["defect"], 20, "REPORT.md ('reported defects 20')")
    check("A replay: defect sentences ordered (COVERAGE line)", sums["ordered"]["defect"], 30, "REPORT.md ('reported defects 30')")
    print(f"note: 'findings: N integrity defects' header totals are baseline {sums['baseline']['findings_defects']}, "
          f"ordered {sums['ordered']['findings_defects']} (a finding count, not a sentence count)")


def original_score():
    result = score_reader_pilot.score()
    stored = load(RUN / "scored-reader-pilot.json")
    check("A original matching: score_reader_pilot.score() equals stored scored-reader-pilot.json",
          json.loads(json.dumps(result)), stored, "reader-pilot-run/scored-reader-pilot.json")
    p = result["pooled"]
    check("A original matching: reference rows", p["tp"] + p["fn"], 286, "REPORT-READER-PILOT.md; paper (286)")
    check("A original matching: full matches", p["tp"], 148, "REPORT-READER-PILOT.md; REPORT.md")
    check("A original matching: unmatched predictions", p["fp"], 20, "REPORT-READER-PILOT.md")
    check("A original matching: precision %", round(100 * p["precision"], 1), 88.1, "REPORT-READER-PILOT.md")
    check("A original matching: recall %", round(100 * p["recall"], 1), 51.7, "REPORT-READER-PILOT.md")
    check("A original matching: precision cluster 95% interval %", [round(100 * x, 1) for x in p["precision_cluster_95"]],
          [76.3, 97.2], "REPORT-READER-PILOT.md")
    check("A original matching: recall cluster 95% interval %", [round(100 * x, 1) for x in p["recall_cluster_95"]],
          [46.0, 62.6], "REPORT-READER-PILOT.md")
    check("A original matching: recall leave-one-out range %", [round(100 * x, 1) for x in p["recall_leave_one_out"]],
          [49.2, 56.4], "REPORT-READER-PILOT.md")
    check("A original matching: span-and-proposition recovery", round(p["span_and_proposition_recall"] * 286), 169,
          "REPORT-READER-PILOT.md (169/286)")
    for case, (refs, tp, fp) in {"18449618": (17, 5, 1), "18646573": (26, 14, 0), "18695072": (146, 69, 2),
                                 "18746849": (67, 38, 14), "18792139": (30, 22, 3)}.items():
        r = result["per_reply"][case]
        check(f"A original matching per reply {case} (rows, matches, unmatched)", [r["reference_rows"], r["tp"], r["fp"]],
              [refs, tp, fp], "REPORT-READER-PILOT.md table")


def paired(packets, refs, rows_path=None):
    per_case_raw = {case: {} for case in refs}
    per_case_audit = {case: {} for case in refs}
    reclass = []
    for name, (case, arm, items) in sorted(packets.items()):
        labels = load(RUN / f"{case}-reference.labels.json")
        rows = load(RUN / "paired-scoring" / f"{name}.labels.json")
        per_case_raw[case][arm] = scorer.score(rows, items, refs[case][0])
        corrected = json.loads(json.dumps(rows))
        for index in audit.CORRECTIONS.get(name, []):
            row = corrected[index - 1]
            assert row["type"] == "citation_mismatch"
            assert type(row["ref"]) is int and not labels[row["ref"] - 1]["pinpoint"]
            reclass.append((name, case, arm, index, row["ref"], row["item"], labels[row["ref"] - 1]["source"]))
            row["type"] = "match"
        per_case_audit[case][arm] = scorer.score(corrected, items, refs[case][0])
    raw = scorer.summarize(per_case_raw)
    post = scorer.summarize(per_case_audit)
    stored_raw = load(RUN / "paired-scoring" / "summary.json")
    stored_post = load(RUN / "paired-scoring" / "null-pinpoint-sensitivity.json")
    check("A paired raw: summarize() equals stored summary.json", json.loads(json.dumps(raw)), stored_raw,
          "paired-scoring/summary.json")
    stripped = {k: v for k, v in stored_post.items() if k not in ("changes", "scope")}
    check("A post hoc: recomputed sensitivity equals stored null-pinpoint-sensitivity.json (less changes/scope)",
          json.loads(json.dumps(post)), stripped, "paired-scoring/null-pinpoint-sensitivity.json")
    stored_changes = [(n, c["row"], c["reference"], c["item"]) for n, rows in stored_post["changes"].items() for c in rows]
    check("A post hoc: reclassification rows equal stored 'changes'", [(r[0], r[3], r[4], r[5]) for r in reclass],
          sorted(stored_changes), "paired-scoring/null-pinpoint-sensitivity.json")
    for label, summary, b, o in (("raw", raw, (77, 169), (109, 209)), ("audited", post, (125, 169), (170, 209))):
        pb, po = summary["pooled"]["baseline"], summary["pooled"]["ordered"]
        check(f"A paired {label}: existing reader matches / 286", pb["tp"], b[0], "REPORT.md; paper")
        check(f"A paired {label}: ordered reader matches / 286", po["tp"], o[0], "REPORT.md; paper")
        check(f"A paired {label}: existing reader predictions (precision denominator)", pb["tp"] + pb["fp"], b[1], "REPORT.md")
        check(f"A paired {label}: ordered reader predictions (precision denominator)", po["tp"] + po["fp"], o[1], "REPORT.md")
    check("A paired raw recall difference (pp)", round(100 * (raw["pooled"]["ordered"]["recall"] - raw["pooled"]["baseline"]["recall"]), 1), 11.2, "REPORT.md")
    check("A paired raw recall interval (pp)", [round(100 * x, 1) for x in raw["paired_reply_cluster_95"]["recall"]], [-1.3, 37.0], "REPORT.md")
    check("A audited recall difference (pp)", round(100 * (post["pooled"]["ordered"]["recall"] - post["pooled"]["baseline"]["recall"]), 1), 15.7, "REPORT.md")
    check("A audited recall interval (pp)", [round(100 * x, 1) for x in post["paired_reply_cluster_95"]["recall"]], [0.8, 23.0], "REPORT.md")
    check("A post hoc: number of reclassified rows", len(reclass), 109, "REPORT.md ('109 specifically verified rows')")
    check("A audited: ordered reference rows left unmatched", 286 - post["pooled"]["ordered"]["tp"], 116, "paper")
    check("A paired: reference rows", sum(v[0] for v in refs.values()), 286, "PLAN-ORDERED-READER-SCORING.md; paper")
    if rows_path:
        lines = ["packet\tcase\tarm\tscorer_row\treference_row\treader_item\treference_source"]
        lines += ["\t".join(map(str, r)) for r in reclass]
        Path(rows_path).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    by = {}
    for r in reclass:
        by.setdefault((r[0], r[1], r[2]), []).append(r[3])
    for (name, case, arm), rows in by.items():
        print(f"reclassified {name} ({case}, {arm}): {len(rows)} scorer rows {rows}")


def main():
    rows_path = sys.argv[sys.argv.index("--rows") + 1] if "--rows" in sys.argv else None
    _, units, packets, refs = freezes()
    structural(units)
    review_replay()
    original_score()
    paired(packets, refs, rows_path)
    failed = [c for c in CHECKS if not c[4]]
    known = [c for c in CHECKS if c[4] == "known"]
    for name, recount, reported, source, ok in CHECKS:
        shown = lambda v: (json.dumps(v)[:80] + "...") if len(json.dumps(v)) > 80 else json.dumps(v)
        status = "known   " if ok == "known" else "match   " if ok else "MISMATCH"
        print(f"{status}  {name}: recount {shown(recount)}; recorded {shown(reported)}  [{source}]")
    print(f"{len(CHECKS)} checks, {len(failed)} mismatches, {len(known)} known deviations")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
