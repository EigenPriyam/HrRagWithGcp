"""Application evaluation, quality: DeepEval G-Eval correctness, completeness and
style on the final answer of retrieve -> rerank -> generate.

  uv run python -m src_eval.offline_eval.eval_application --sanity                    # check the judge
  uv run python -m src_eval.offline_eval.eval_application --limit 3                   # smoke test
  uv run python -m src_eval.offline_eval.eval_application                             # 45 questions, live
  uv run python -m src_eval.offline_eval.eval_application --answers results/<pipeline run>.json
  uv run python -m src_eval.offline_eval.eval_application --resume results/<run>.json  # judge what has no score

--answers scores the answers already saved by eval_pipeline (no retrieval or
generation), so the scores line up with that run's faithfulness and relevancy.

  uv run python -m src_eval.offline_eval.eval_application --judge-model vertex/gemini-3.8-flash

OpenAI models need OPENAI_API_KEY in .env; vertex/... models need PROJECT_ID (see
src_eval/models.py). A live run also needs JINA_API_KEY, QDRANT_URL and QDRANT_API_KEY.
"""
import argparse
import json
import os
import re
from datetime import datetime

# Imported first: it loads .env and sets DeepEval's timeouts before deepeval is imported.
from src_eval.offline_eval.eval_pipeline import (
    FINAL_K,
    GROUPS,
    JUDGE_MODEL,
    RERANKER_MODEL,
    TOP_K,
    build_records,
)

from deepeval import evaluate
from deepeval.evaluate import AsyncConfig
from deepeval.metrics import GEval
from deepeval.metrics.g_eval import Rubric
from deepeval.test_case import LLMTestCase, SingleTurnParams

from src_eval import config
from src_eval.offline_eval.eval_generator import DATASET_PATH, summarize
from src_eval.generator import resolve_model
from src_eval.offline_eval.harness import RESULTS_DIR, THRESHOLD, _cell, load_goldens, print_summary
from src_eval.models import check_model_env, judge_model as to_judge, judge_concurrency
from src_eval.reranker import RerankingRetriever
from src_eval.vector_store import SEARCH_TYPES, get_retriever, load_vector_store

METRICS = ("Correctness", "Completeness", "Style")

WITH_REFERENCE = [SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT,
                  SingleTurnParams.EXPECTED_OUTPUT]
WITHOUT_REFERENCE = [SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT]

# Each metric: what the judge sees, the steps it follows, and its 0-10 rubric.
SPECS = {
    # Reference-based: is what the answer says true? Coverage is not judged.
    "Correctness": {
        "evaluation_params": WITH_REFERENCE,
        "evaluation_steps": [
            "Compare only the factual claims in the actual output against the expected output.",
            "A claim is wrong only if it CONTRADICTS the expected output or is factually false. Judge truth, not completeness.",
            "Narrowing or widening a condition of the expected output, such as who is eligible, how many, or by when, is a contradiction.",
            "A factually accurate answer must score at least 9 out of 10, even if it is shorter or covers fewer points than the expected output.",
            "Do NOT deduct for brevity, missing elaboration, or omitted points: omissions are not errors here.",
            "Additional information that does not contradict the expected output must NEVER lower the score.",
        ],
        "rubric": [
            (9, 10, "All stated claims are correct and consistent with the expected output. No contradictions. Brevity is fine."),
            (5, 8, "Mostly correct but one minor inaccuracy."),
            (0, 4, "Contains a clear factual error or a claim that contradicts the expected output."),
        ],
    },
    # Reference-based: are the key points there? Truth is not judged.
    "Completeness": {
        "evaluation_params": WITH_REFERENCE,
        "evaluation_steps": [
            "Identify the key points contained in the expected output.",
            "Check how many of those key points are addressed in the actual output.",
            "Penalize the actual output for each key point from the expected output that it omits or only partially covers.",
            "Judge coverage only. Do NOT lower the score because a covered point is stated incorrectly: factual correctness is judged separately.",
            "Do NOT penalize the actual output for adding extra information beyond the expected output.",
        ],
        "rubric": [
            (9, 10, "Addresses essentially all key points in the expected output."),
            (5, 8, "Covers the main key points but misses one or more."),
            (0, 4, "Misses several key points; only partially covers the expected output."),
        ],
    },
    # Reference-free: tone only, for an HR assistant answering an employee.
    "Style": {
        "evaluation_params": WITHOUT_REFERENCE,
        "evaluation_steps": [
            "Judge only the style and tone of the actual output as a friendly HR assistant replying to an employee, not whether it is correct or complete.",
            "Reward a warm, professional, plain-language reply that answers the question directly and addresses the employee naturally.",
            "A narrow question should get a short direct answer. A broad question may use a list, and a clear list must NOT be penalized.",
            "Company form codes, clause numbers and leave codes are expected. Unexplained abbreviations or jargon that an employee would not understand should be penalized.",
            "Source citations in square brackets such as [leave_policy.txt] are required by the product: ignore them completely.",
            "Penalize replies that are stiff, bureaucratic, robotic, copied verbatim like policy text, padded, or cold towards the employee.",
            "Do NOT reward or penalize correctness, completeness, or length on its own.",
        ],
        "rubric": [
            (9, 10, "Friendly, plain and direct: reads like a helpful HR colleague answering the employee."),
            (7, 8, "Clear and professional, fully acceptable, though somewhat neutral."),
            (4, 6, "Understandable but stiff, policy-like, padded or awkwardly structured."),
            (0, 3, "Cold, robotic, confusing or jargon-heavy; not a reply to an employee."),
        ],
    },
}


def build_metric(name: str, judge_model: str) -> GEval:
    spec = SPECS[name]
    return GEval(
        name=name,
        evaluation_params=spec["evaluation_params"],
        evaluation_steps=spec["evaluation_steps"],
        rubric=[Rubric(score_range=(lo, hi), expected_outcome=text)
                for lo, hi, text in spec["rubric"]],
        threshold=THRESHOLD,
        model=to_judge(judge_model),
    )


def make_test_case(gid: str, record: dict) -> LLMTestCase:
    return LLMTestCase(name=gid, input=record["query"], actual_output=record["answer"],
                       expected_output=record["ideal_answer"])


def judge(records: dict, judge_model: str, run_config: dict, save) -> list[str]:
    """Score whatever has no score yet, one metric at a time, saving after each.
    Returns the errors."""
    errors = []
    for name in METRICS:
        todo = {gid: r for gid, r in records.items() if name not in r["scores"]}
        if not todo:
            continue
        print(f"\nJudging {name} on {len(todo)} question(s)")
        try:
            result = evaluate(
                test_cases=[make_test_case(gid, r) for gid, r in todo.items()],
                metrics=[build_metric(name, judge_model)],
                hyperparameters=run_config,
                async_config=AsyncConfig(max_concurrent=judge_concurrency()),
            )
        except Exception as e:
            errors.append(f"{name}: judging stopped ({type(e).__name__}: {e})")
            continue
        for test in result.test_results:
            for m in test.metrics_data or []:
                if m.score is None:
                    errors.append(f"{test.name} / {name}: {m.error}")
                else:
                    # DeepEval appends " [GEval]" to m.name, so use our own name.
                    records[test.name]["scores"][name] = m.score
                    records[test.name]["judge_reasons"][name] = m.reason
        save()
    return errors


def to_markdown(report: dict) -> str:
    summary = report["summary"]
    groups = [g for g in GROUPS if g in summary]
    lines = ["# Application eval: quality", ""]
    lines += [f"- **{k}**: {v}" for k, v in report["config"].items()]

    lines += ["", "## Summary", "", "| metric | " + " | ".join(groups) + " |",
              "|---" * (len(groups) + 1) + "|"]
    for name in METRICS:
        values = [f"{summary[g][name]:.3f}" if name in summary[g] else "-" for g in groups]
        lines.append(f"| {name} | " + " | ".join(values) + " |")

    def mark(q):
        if any(s < THRESHOLD for s in q["scores"].values()):
            return "❌"
        return "✅" if len(q["scores"]) == len(METRICS) else "➖"

    lines += ["", "## Questions", "", "| result | id | " + " | ".join(METRICS) + " |",
              "|---" * (len(METRICS) + 2) + "|"]
    for gid, q in report["per_question"].items():
        values = [f"{q['scores'][n]:.2f}" if n in q["scores"] else "-" for n in METRICS]
        lines.append(f"| {mark(q)} | {gid} | " + " | ".join(values) + " |")

    if report["errors"]:
        lines += ["", "## Metric errors", ""] + [f"- {_cell(e)}" for e in report["errors"]]

    for gid, q in report["per_question"].items():
        lines += ["", "---", "", f"## {mark(q)} {gid} ({q['question_type']})", "",
                  f"**Input:** {q['query']}", "",
                  f"**Expected output:** {q['ideal_answer']}", "",
                  "**Actual output:**", "", q["answer"], "",
                  "| Status | Metric | Score | Threshold | Reason |", "|---|---|---|---|---|"]
        for name in METRICS:
            if name in q["scores"]:
                score = q["scores"][name]
                status = "✅ PASS" if score >= THRESHOLD else "❌ FAIL"
                reason = q["judge_reasons"].get(name) or "-"
                lines.append(f"| {status} | {name} | {score:.2f} | {THRESHOLD:.2f} | {_cell(reason)} |")
            else:
                lines.append(f"| not run | {name} | - | {THRESHOLD:.2f} | No judge score in this run. |")
    return "\n".join(lines) + "\n"


def save_report(report: dict, path: str) -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    report["summary"] = summarize(report["per_question"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    with open(path.removesuffix(".json") + ".md", "w", encoding="utf-8") as f:
        f.write(to_markdown(report))


def load_report(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def from_saved_answers(path: str, limit: int | None) -> tuple[dict, dict]:
    """Records and settings of a saved pipeline run, without its scores."""
    source = load_report(path)
    records = {
        gid: {**r, "scores": {}, "judge_reasons": {}}
        for gid, r in list(source["per_question"].items())[:limit]
    }
    return records, {**source["config"], "answers_from": path}


def run_live(args) -> tuple[dict, dict]:
    """Run the pipeline once per golden question."""
    config.check_env()
    config.RERANKER_MODEL_NAME = args.reranker_model  # read by reranker.rerank()
    goldens = load_goldens(args.goldens)[: args.limit]
    collection = config.collection_name(args.chunk_size, args.chunk_overlap)
    retriever = RerankingRetriever(
        get_retriever(load_vector_store(collection, args.search_type), k=args.top_k),
        final_k=args.final_k,
    )
    # DeepEval hyperparameter values must be strings or numbers.
    run_config = {
        "collection": collection,
        "search_type": args.search_type,
        "top_k": args.top_k,
        "final_k": args.final_k,
        "chunk_size": args.chunk_size,
        "chunk_overlap": args.chunk_overlap,
        "embedding_model": config.EMBEDDING_MODEL_NAME,
        "reranker_model": args.reranker_model,
        "generator_model": resolve_model(args.model),
        "golden_set": args.goldens,
    }
    return build_records(retriever, goldens, run_config["generator_model"]), run_config


# Judge sanity check: one good answer and three answers each broken in one way.
SANITY_QUERY = "If I don't use up all my vacation this year, can I keep any of it?"
SANITY_IDEAL = ("Up to 10 unused annual leave days can be carried forward to the next year, "
                "and they expire if not used by 31 March.")
SANITY_CASES = {
    # name: (metric that should fail, answer)
    "good": (None, "Yes, you can! Up to 10 unused annual leave days move to next year. "
                   "Just use them by 31 March, or they expire. [leave_policy.txt]"),
    "wrong number": ("Correctness", "Yes, you can! Up to 15 unused annual leave days move to next "
                                    "year. Just use them by 31 March, or they expire."),
    "missing deadline": ("Completeness", "Yes, you can! Up to 10 unused annual leave days move "
                                         "to next year."),
    "stiff tone": ("Style", "Pursuant to the extant provision, carry-forward of unavailed AL is "
                            "restricted to a quantum of 10 days, which shall stand lapsed if "
                            "unavailed as on 31 March."),
}


def sanity_check(judge_model: str) -> bool:
    """The good answer should pass all three metrics, and each broken one should
    fail its own metric."""
    ok = True
    for case, (broken, answer) in SANITY_CASES.items():
        record = {"query": SANITY_QUERY, "ideal_answer": SANITY_IDEAL, "answer": answer}
        print(f"\n{case}")
        for name in METRICS:
            metric = build_metric(name, judge_model)
            metric.measure(make_test_case(case, record), _show_indicator=False)
            passed = metric.score >= THRESHOLD
            expected = broken in (None, name)
            note = ""
            if expected and passed != (broken is None):
                ok = False
                note = "  <-- unexpected"
            print(f"  {name:<14} {metric.score:.2f}{note}")
    print("\nSanity check passed." if ok else "\nSanity check FAILED: read the rubrics again.")
    return ok


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--search-type", choices=list(SEARCH_TYPES), default="hybrid")
    p.add_argument("--top-k", type=int, default=TOP_K)
    p.add_argument("--final-k", type=int, default=FINAL_K)
    p.add_argument("--reranker-model", default=RERANKER_MODEL)
    p.add_argument("--chunk-size", type=int, default=config.CHUNK_SIZE)
    p.add_argument("--chunk-overlap", type=int, default=config.CHUNK_OVERLAP)
    p.add_argument("--model", help="generator model (default: GENERATOR_MODEL or gpt-4.1-mini)")
    p.add_argument("--judge-model", default=JUDGE_MODEL)
    p.add_argument("--goldens", default=DATASET_PATH)
    p.add_argument("--limit", type=int, help="evaluate only the first N questions")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--sanity", action="store_true",
                        help="check the judge on deliberately broken answers")
    source.add_argument("--answers", help="saved pipeline run: score its answers")
    source.add_argument("--resume", help="saved run of this script: judge what has no score")
    args = p.parse_args()

    if args.resume:
        check_model_env(load_report(args.resume)["config"]["judge_model"])
    elif args.sanity or args.answers:
        check_model_env(args.judge_model)
    else:
        check_model_env(resolve_model(args.model), args.judge_model)

    if args.sanity:
        raise SystemExit(0 if sanity_check(args.judge_model) else 1)

    if args.resume:
        path = args.resume
        report = load_report(path)
    else:
        if args.answers:
            records, run_config = from_saved_answers(args.answers, args.limit)
        else:
            records, run_config = run_live(args)
        run_config |= {"judge_model": args.judge_model, "questions": len(records)}
        report = {"config": run_config, "summary": {}, "per_question": records, "errors": []}
        path = os.path.join(RESULTS_DIR, "{}_application_{}_q{}.json".format(
            datetime.now().strftime("%Y%m%d-%H%M%S"),
            re.sub(r"[^\w.-]", "-", run_config["generator_model"]),
            len(records)))
        save_report(report, path)  # keep the answers even if judging is interrupted

    report["errors"] = judge(report["per_question"], report["config"]["judge_model"],
                             report["config"], lambda: save_report(report, path))
    save_report(report, path)
    print_summary("application: quality", report)
    print(f"\nSaved: {path}\nSaved: {path.removesuffix('.json')}.md")


if __name__ == "__main__":
    main()
