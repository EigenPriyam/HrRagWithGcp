"""Recover the scores DeepEval had finished when a generator run crashed.

  uv run python -m src_eval.offline_eval.recover_scores                     # latest run
  uv run python -m src_eval.offline_eval.recover_scores results/<run>.json

Reads files only, no model calls. DeepEval keeps one temporary file, which the
next run replaces, so recover before starting another run.
"""
import argparse
import glob
import json
import os

from src_eval.offline_eval.generator_report import write_markdown
from src_eval.offline_eval.harness import RESULTS_DIR, print_summary

PARTIAL_RUN_PATH = os.path.join(".deepeval", ".temp_test_run_data.json")
METRICS = ("Faithfulness", "Answer Relevancy")


def _retrieval_context(record: dict) -> list[str]:
    # Must match what eval_generator passes to LLMTestCase.
    return [f"Source: {c['source']}\n{c['text']}" for c in record["context"]]


def fill_scores(report: dict) -> int:
    """Copy finished scores into the report. Returns how many were found.
    A score is used only if question, answer, context and judge model all match."""
    if not os.path.exists(PARTIAL_RUN_PATH):
        return 0
    with open(PARTIAL_RUN_PATH, encoding="utf-8") as f:
        cases = json.load(f).get("testCases", [])

    records = report["per_question"]
    judge = report["config"]["judge_model"]
    found = 0
    for case in cases:
        record = next((r for r in records.values()
                       if r["query"] == case.get("input")
                       and r["answer"] == case.get("actualOutput")
                       and _retrieval_context(r) == case.get("retrievalContext")), None)
        if record is None:
            continue
        for m in case.get("metricsData") or []:
            if m.get("score") is not None and m.get("evaluationModel") == judge:
                record["scores"][m["name"]] = m["score"]
                record["judge_reasons"][m["name"]] = m.get("reason")
                found += 1
    return found


def missing_scores(report: dict) -> list[str]:
    errors = []
    for gid, r in report["per_question"].items():
        missing = [m for m in METRICS if m not in r["scores"]]
        if missing:
            errors.append(f"{gid} / {', '.join(missing)}: not finished before the run stopped")
    return errors


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("json_file", nargs="?", help="saved run (default: the latest)")
    args = p.parse_args()

    runs = sorted(glob.glob(os.path.join(RESULTS_DIR, "*_generator_*.json")))
    path = args.json_file or (runs[-1] if runs else None)
    if not path:
        raise SystemExit("No saved generator run found.")
    with open(path, encoding="utf-8") as f:
        report = json.load(f)

    found = fill_scores(report)
    if not found:
        raise SystemExit(f"No saved scores match {path}.")

    from src_eval.offline_eval.eval_generator import summarize  # here to avoid a circular import

    report["summary"] = summarize(report["per_question"])
    report["errors"] = missing_scores(report)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"Recovered {found} of {len(report['per_question']) * len(METRICS)} scores.")
    print_summary(f"recovered run: {path}", report)
    print(f"\nSaved: {path}\nSaved: {write_markdown(path)}")


if __name__ == "__main__":
    main()
