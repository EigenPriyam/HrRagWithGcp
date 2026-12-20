"""Readable Markdown report for a generator eval run.

eval_generator writes it automatically. To rebuild it from a saved run:

  uv run python -m src_eval.offline_eval.generator_report results/<run>_generator_<...>.json
"""
import argparse
import json

from src_eval.offline_eval.harness import THRESHOLD, _cell

GROUPS = ("overall", "conceptual", "identifier", "mixed", "unanswerable")
JUDGE_METRICS = ("Faithfulness", "Answer Relevancy")
CHECKS = (("declined", "Declined"), ("has_citation", "Has citation"),
          ("valid_citation", "Valid citation"), ("golden_citation", "Golden citation"))


def _judged(q: dict) -> tuple:
    """Metrics that decide pass or fail. A correct refusal scores low on
    relevancy, so unanswerable questions are not failed on it."""
    return JUDGE_METRICS if q["answerable"] else ("Faithfulness",)


def _mark(q: dict) -> str:
    scores = q["scores"]
    if any(scores[n] < THRESHOLD for n in _judged(q) if n in scores):
        return "❌"
    if not q["answerable"] and not scores["declined"]:
        return "❌"  # it should have said the documents do not say
    return "✅" if all(n in scores for n in _judged(q)) else "➖"


def _metric_rows(q: dict) -> list[tuple]:
    scores, reasons = q["scores"], q["judge_reasons"]
    rows = []
    for name in JUDGE_METRICS:
        if name not in scores:
            rows.append(("not run", name, "-", f"{THRESHOLD:.2f}", "No judge score in this run."))
            continue
        if name in _judged(q):
            status = "✅ PASS" if scores[name] >= THRESHOLD else "❌ FAIL"
        else:
            status = "info"
        rows.append((status, name, f"{scores[name]:.2f}", f"{THRESHOLD:.2f}", reasons.get(name) or "-"))
    for key, label in CHECKS:
        if key in scores:
            rows.append(("info", label, f"{scores[key]:.2f}", "-", "Code check, no judge."))
    return rows


def _question_block(gid: str, q: dict) -> list[str]:
    lines = [f"## {_mark(q)} {gid} ({q['question_type']})", "",
             f"**Input:** {q['query']}", "",
             f"**Expected output:** {q['ideal_answer']}", "",
             "**Actual output:**", "", q["answer"], "",
             "| Status | Metric | Score | Threshold | Reason |",
             "|---|---|---|---|---|"]
    lines += ["| " + " | ".join(_cell(v) for v in row) + " |" for row in _metric_rows(q)]

    lines += ["", "### Context sent to the generator"]
    for i, c in enumerate(q["context"], 1):
        label = "" if "golden" not in c else (" (golden)" if c["golden"] else " (distractor)")
        lines += ["", f"#### {i}. {c['source']}{label}", "", "```text", c["text"], "```"]
    return lines


def to_markdown(report: dict) -> str:
    lines = ["# Generator eval", ""]
    lines += [f"- **{k}**: {v}" for k, v in report["config"].items()]

    summary = report["summary"]
    groups = [g for g in GROUPS if g in summary]
    names = list(dict.fromkeys(n for g in groups for n in summary[g]))
    lines += ["", "## Summary", "", "| metric | " + " | ".join(groups) + " |",
              "|---" * (len(groups) + 1) + "|"]
    for name in names:
        values = [f"{summary[g][name]:.3f}" if name in summary[g] else "-" for g in groups]
        lines.append(f"| {name} | " + " | ".join(values) + " |")

    lines += ["", "## Questions", "", "| result | id | " + " | ".join(JUDGE_METRICS) + " |",
              "|---|---|---|---|"]
    for gid, q in report["per_question"].items():
        values = [f"{q['scores'][n]:.2f}" if n in q["scores"] else "-" for n in JUDGE_METRICS]
        lines.append(f"| {_mark(q)} | {gid} | " + " | ".join(values) + " |")

    if report["errors"]:
        lines += ["", "## Metric errors", ""] + [f"- {_cell(e)}" for e in report["errors"]]

    for gid, q in report["per_question"].items():
        lines += ["", "---", ""] + _question_block(gid, q)
    return "\n".join(lines) + "\n"


def write_markdown(json_path: str) -> str:
    with open(json_path, encoding="utf-8") as f:
        report = json.load(f)
    path = json_path.removesuffix(".json") + ".md"
    with open(path, "w", encoding="utf-8") as f:
        f.write(to_markdown(report))
    return path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("json_files", nargs="+")
    for path in p.parse_args().json_files:
        print(f"Saved: {write_markdown(path)}")


if __name__ == "__main__":
    main()
