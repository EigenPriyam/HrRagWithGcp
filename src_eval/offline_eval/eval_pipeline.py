"""Pipeline evaluation: retrieve -> rerank -> generate, scored live with DeepEval
contextual relevancy, faithfulness and answer relevancy.

Defaults are the settings of the chosen retriever and generator reports:
hybrid, top_k=10, jina-reranker-v3.5, final_k=5, chunks 500/60, gpt-4.1-mini.

  uv run python -m src_eval.offline_eval.eval_pipeline --limit 3        # smoke test
  uv run python -m src_eval.offline_eval.eval_pipeline                  # 45 answerable questions
  uv run python -m src_eval.offline_eval.eval_pipeline --resume results/<run>.json   # judge what has no score

Needs JINA_API_KEY, QDRANT_URL and QDRANT_API_KEY in .env, plus OPENAI_API_KEY for
OpenAI models or PROJECT_ID for vertex/... models (see src_eval/models.py).
"""
import argparse
import json
import os
import re
import time
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")  # before deepeval is imported
# The judge model can take longer than DeepEval's 88s default on a 5-chunk context.
os.environ.setdefault("DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE", "300")
os.environ.setdefault("DEEPEVAL_PER_TASK_TIMEOUT_SECONDS_OVERRIDE", "900")

import requests  # noqa: E402
from deepeval import evaluate  # noqa: E402
from deepeval.evaluate import AsyncConfig  # noqa: E402
from deepeval.metrics import (  # noqa: E402
    AnswerRelevancyMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
)
from deepeval.test_case import LLMTestCase  # noqa: E402

from src_eval import config  # noqa: E402
from src_eval.offline_eval.eval_generator import DATASET_PATH, summarize  # noqa: E402
from src_eval.generator import generate, resolve_model  # noqa: E402
from src_eval.offline_eval.harness import RESULTS_DIR, THRESHOLD, _cell, load_goldens, print_summary  # noqa: E402
from src_eval.models import check_model_env, default_judge, judge_concurrency, judge_model  # noqa: E402
from src_eval.reranker import RerankingRetriever  # noqa: E402
from src_eval.vector_store import SEARCH_TYPES, get_retriever, load_vector_store  # noqa: E402

JUDGE_MODEL = default_judge("gpt-6.1-sol")
RERANKER_MODEL = "jina-reranker-v3.5"
TOP_K = 10
FINAL_K = 5
METRICS = {
    "Contextual Relevancy": ContextualRelevancyMetric,
    "Faithfulness": FaithfulnessMetric,
    "Answer Relevancy": AnswerRelevancyMetric,
}
GROUPS = ("overall", "conceptual", "identifier", "mixed", "unanswerable")


def retrieve(retriever, query: str, attempts: int = 5) -> list:
    """Jina rate-limits bursts, so wait and try again."""
    for attempt in range(1, attempts + 1):
        try:
            return retriever.invoke(query)
        except requests.RequestException as e:
            if attempt == attempts:
                raise
            print(f"  retrieval failed ({type(e).__name__}), retry {attempt}")
            time.sleep(5 * attempt)


def build_records(retriever, goldens: list[dict], generator_model: str) -> dict:
    """Run the live pipeline once per question."""
    records = {}
    for i, g in enumerate(goldens, 1):
        context = []
        for d in retrieve(retriever, g["query"]):
            chunk = {"source": d.metadata.get("source"), "text": d.page_content}
            for key in ("retrieval_rank", "rerank_score"):
                if key in d.metadata:
                    chunk[key] = d.metadata[key]
            context.append(chunk)
        records[g["id"]] = {
            "question_type": g["question_type"],
            "answerable": g["answerable"],
            "query": g["query"],
            "ideal_answer": g["ideal_answer"],
            "answer": generate(g["query"], context, generator_model),
            "context": context,
            "scores": {},
            "judge_reasons": {},
        }
        print(f"generated {i}/{len(goldens)}: {g['id']}")
    return records


def make_test_case(gid: str, record: dict, metric: str) -> LLMTestCase:
    # Faithfulness gets file names so that citations count as supported (as in the
    # generator eval). Contextual relevancy scores the chunk text only.
    if metric == "Contextual Relevancy":
        context = [c["text"] for c in record["context"]]
    else:
        context = [f"Source: {c['source']}\n{c['text']}" for c in record["context"]]
    return LLMTestCase(name=gid, input=record["query"], actual_output=record["answer"],
                       retrieval_context=context)


def judge(records: dict, run_config: dict, save) -> list[str]:
    """Score whatever has no score yet, one metric at a time, saving after each
    so a crash loses only the metric in progress. Returns the errors."""
    errors = []
    for name, metric_class in METRICS.items():
        todo = {gid: r for gid, r in records.items() if name not in r["scores"]}
        if not todo:
            continue
        print(f"\nJudging {name} on {len(todo)} question(s)")
        try:
            result = evaluate(
                test_cases=[make_test_case(gid, r, name) for gid, r in todo.items()],
                metrics=[metric_class(threshold=THRESHOLD, model=judge_model(run_config["judge_model"]),
                                      include_reason=True)],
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
                    records[test.name]["scores"][name] = m.score
                    records[test.name]["judge_reasons"][name] = m.reason
        save()
    return errors


def to_markdown(report: dict) -> str:
    summary = report["summary"]
    groups = [g for g in GROUPS if g in summary]
    lines = ["# Pipeline eval", ""]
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
        lines += ["", "### Retrieved chunks"]
        for i, c in enumerate(q["context"], 1):
            extra = (f" (was #{c['retrieval_rank']}, rerank score {c['rerank_score']})"
                     if "rerank_score" in c else "")
            lines += ["", f"#### {i}. {c['source']}{extra}", "", "```text", c["text"], "```"]
    return "\n".join(lines) + "\n"


def save_report(report: dict, path: str) -> None:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    report["summary"] = summarize(report["per_question"])
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    with open(path.removesuffix(".json") + ".md", "w", encoding="utf-8") as f:
        f.write(to_markdown(report))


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
    p.add_argument("--resume", help="saved run: keep its answers and judge what has no score")
    args = p.parse_args()

    if args.resume:
        with open(args.resume, encoding="utf-8") as f:
            check_model_env(json.load(f)["config"]["judge_model"])
    else:
        check_model_env(resolve_model(args.model), args.judge_model)

    if args.resume:
        path = args.resume
        with open(path, encoding="utf-8") as f:
            report = json.load(f)
    else:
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
            "judge_model": args.judge_model,
            "golden_set": args.goldens,
            "questions": len(goldens),
        }
        records = build_records(retriever, goldens, run_config["generator_model"])
        report = {"config": run_config, "summary": {}, "per_question": records, "errors": []}
        path = os.path.join(RESULTS_DIR, "{}_pipeline_{}_{}_q{}.json".format(
            datetime.now().strftime("%Y%m%d-%H%M%S"),
            re.sub(r"[^\w.-]", "-", run_config["generator_model"]),
            args.reranker_model, len(goldens)))
        save_report(report, path)  # keep the answers even if judging is interrupted

    report["errors"] = judge(report["per_question"], report["config"],
                             lambda: save_report(report, path))
    save_report(report, path)
    print_summary("rag pipeline", report)
    print(f"\nSaved: {path}\nSaved: {path.removesuffix('.json')}.md")


if __name__ == "__main__":
    main()
