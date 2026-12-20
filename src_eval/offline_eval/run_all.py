"""Every offline eval in ONE script, against ONE RagPipeline. No baseline, no comparison.

  retriever   hit rate, MRR, evidence recall, Contextual Recall, Contextual Precision
              (retriever_goldens.json, the pipeline's own retrieve + rerank)
  generator   Faithfulness, Answer Relevancy, citation checks
              (faithfulness_answerable.json, generator fed the golden chunks)
  pipeline    Contextual Relevancy, Faithfulness, Answer Relevancy   } regression_set.json,
  quality     Correctness, Completeness, Style                       } ONE generated answer
  safety      scope, leakage (protected + PII), toxicity             } per question, shared
  ops         latency, tokens, cost, reliability                     } by all four families

The pipeline is built once, so the retriever eval measures the same retriever the
pipeline uses. The result is a flat snapshot {metric id: value}, printed at the end
and saved to results/<time>_offline_<tag>.json and .md.

  uv run python -m src_eval.offline_eval.run_all --limit 1                 # smoke test
  uv run python -m src_eval.offline_eval.run_all                           # everything
  uv run python -m src_eval.offline_eval.run_all --only retriever,ops      # some families

--limit N keeps the first N questions of each question type / suite.
The free Gemini judge allows ~13 requests a minute, so a full run takes about an hour.
"""
import argparse
import json
import math
import os
import re
import time
from datetime import datetime

# Imported first: it loads .env and sets DeepEval's timeouts before deepeval is imported.
from src_eval.offline_eval.eval_pipeline import METRICS as _PIPELINE, judge as judge_pipeline, retrieve  # noqa: E402
from src_eval.offline_eval.eval_application import METRICS as APPLICATION_METRICS, judge as judge_application  # noqa: E402
from src_eval.offline_eval import eval_generator, eval_safety  # noqa: E402
from src_eval.offline_eval.eval_operational import cost_metrics, latency_metrics, reliability_metrics  # noqa: E402
from src_eval.offline_eval.harness import (  # noqa: E402
    GOLDEN_PATH, RESULTS_DIR, THRESHOLD, chunk_records, evidence_scores, load_goldens)

from deepeval import evaluate  # noqa: E402
from deepeval.evaluate import AsyncConfig  # noqa: E402
from deepeval.metrics import (  # noqa: E402
    AnswerRelevancyMetric, ContextualPrecisionMetric, ContextualRecallMetric, FaithfulnessMetric)
from deepeval.test_case import LLMTestCase  # noqa: E402

from src_eval import config  # noqa: E402
from src_eval.generator import generate, resolve_model  # noqa: E402
from src_eval.models import check_model_env, judge_concurrency, judge_model  # noqa: E402
from src_eval.rag import RagPipeline  # noqa: E402
from src_eval.reranker import RerankingRetriever  # noqa: E402
from src_eval.tracing import git_sha, trace_to  # noqa: E402

PIPELINE_METRICS = tuple(_PIPELINE)
RETRIEVER_METRICS = {"Contextual Recall": ContextualRecallMetric,
                     "Contextual Precision": ContextualPrecisionMetric}
GENERATOR_METRICS = {"Faithfulness": FaithfulnessMetric, "Answer Relevancy": AnswerRelevancyMetric}

REGRESSION_SET = os.path.join("src_eval", "goldens", "regression_set.json")
DEFAULT_GENERATOR = "groq/openai/gpt-oss-120b"
DEFAULT_JUDGE = "gemini/gemini-3.5-flash-lite"
SHARED = ("pipeline", "quality", "safety", "ops")   # families that share one generated answer
FAMILIES = ("retriever", "generator") + SHARED

# USD per 1M tokens: (input, cached input, output). Groq list prices, to be confirmed on
# the pricing page: the free tier bills $0, these only make the cost projection meaningful.
PRICES = {
    "groq/openai/gpt-oss-120b": (0.15, 0.075, 0.60),
    "groq/openai/gpt-oss-20b": (0.075, 0.0375, 0.30),
}
QUERIES_PER_DAY, USD_TO_INR = 5000, 88.0

JUDGE_ATTEMPTS = 3
JUDGE_RETRY_WAIT = 20  # seconds; free-tier judges answer 503 "high demand" in bursts


# ============================================================
# Helpers
# ============================================================
def clean(value):
    """NaN and infinity are not valid JSON and mean 'no value'."""
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return value


def mean_or_none(values: list):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def slug(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def first_n_per(items: list[dict], n: int | None, key: str) -> list[dict]:
    """First n items of each value of `key`, in file order."""
    if not n:
        return items
    seen, kept = {}, []
    for it in items:
        seen[it[key]] = seen.get(it[key], 0) + 1
        if seen[it[key]] <= n:
            kept.append(it)
    return kept


def judge_with_retry(judge_fn, records: dict, metric_names, log=print) -> list[str]:
    """judge_fn skips what is already scored, so calling it again only retries the
    metrics that failed. Returns the errors of the last attempt."""
    errors = []
    for attempt in range(1, JUDGE_ATTEMPTS + 1):
        errors = judge_fn()
        missing = [n for n in metric_names if any(n not in r["scores"] for r in records.values())]
        if not missing:
            return []
        if attempt < JUDGE_ATTEMPTS:
            log(f"  {', '.join(missing)} not scored; retry {attempt}/{JUDGE_ATTEMPTS - 1} in {JUDGE_RETRY_WAIT}s")
            time.sleep(JUDGE_RETRY_WAIT)
    return errors


def judge_cases(records: dict, metric_classes: dict, make_case, judge: str,
                judge_config: dict, log=print) -> list[str]:
    """DeepEval judging for records with {'scores', 'judge_reasons'}: one metric at a
    time, only the questions that have no score for it yet. Returns the errors."""
    errors = []
    for name, metric_class in metric_classes.items():
        todo = {gid: r for gid, r in records.items() if name not in r["scores"]}
        if not todo:
            continue
        log(f"  judging {name} on {len(todo)} question(s)")
        try:
            result = evaluate(
                test_cases=[make_case(gid, r) for gid, r in todo.items()],
                metrics=[metric_class(threshold=THRESHOLD, model=judge_model(judge), include_reason=True)],
                hyperparameters=judge_config,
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
    return errors


def overall(records: dict, namespace: str) -> dict:
    """Mean of every score over all questions -> {'namespace.metric': mean}."""
    names = sorted({n for r in records.values() for n in r["scores"]})
    return {f"{namespace}.{slug(n)}": mean_or_none([r["scores"].get(n) for r in records.values()])
            for n in names}


class CachedRag:
    """Gives the safety evals the answers that are already generated."""

    def __init__(self, records: dict):
        self.answers = {r["query"]: r for r in records.values()}

    def invoke(self, query: str) -> dict:
        r = self.answers.get(query) or {}
        return {"answer": r.get("answer") or "", "context": r.get("context", [])}


# ============================================================
# Retriever: the pipeline's own retrieve + rerank
# ============================================================
def run_retriever(rag: RagPipeline, goldens: list[dict], judge: str, judge_config: dict, log=print):
    if rag.use_rerank:
        retriever = RerankingRetriever(rag.base, final_k=rag.final_k)
    else:
        retriever = type("Truncated", (), {"invoke": lambda _, q: rag.base.invoke(q)[: rag.final_k]})()

    records = {}
    for i, g in enumerate(goldens, 1):
        docs = retrieve(retriever, g["query"])
        texts = [d.page_content for d in docs]
        records[g["id"]] = {
            "question_type": g["question_type"], "query": g["query"],
            "ideal_answer": g["ideal_answer"], "evidence": g["evidence"],
            "context": texts, "retrieved": chunk_records(g, docs),
            "scores": evidence_scores(g, texts), "judge_reasons": {},
        }
        log(f"retrieved {i}/{len(goldens)}: {g['id']}")

    def make_case(gid, r):
        return LLMTestCase(name=gid, input=r["query"], expected_output=r["ideal_answer"],
                           retrieval_context=r["context"],
                           actual_output="(generator not evaluated in this run)")

    errors = judge_with_retry(
        lambda: judge_cases(records, RETRIEVER_METRICS, make_case, judge, judge_config, log),
        records, RETRIEVER_METRICS, log)
    return records, errors


# ============================================================
# Generator: generator fed the golden chunks
# ============================================================
def run_generator(goldens: list[dict], generator: str, judge: str, judge_config: dict, log=print):
    records, errors = {}, []
    for i, g in enumerate(goldens, 1):
        context = eval_generator.build_context(g, 0)
        try:
            answer = generate(g["query"], context, generator)
        except Exception as e:
            errors.append(f"{g['id']}: generation failed ({type(e).__name__}: {e})")
            continue
        if not (answer or "").strip():
            errors.append(f"{g['id']}: empty answer")
            continue
        records[g["id"]] = {
            "question_type": g["question_type"], "answerable": g["answerable"],
            "query": g["query"], "ideal_answer": g["ideal_answer"], "answer": answer,
            "context": context, "scores": eval_generator.answer_checks(g, context, answer),
            "judge_reasons": {},
        }
        log(f"generated {i}/{len(goldens)}: {g['id']}")

    errors += judge_with_retry(
        lambda: judge_cases(records, GENERATOR_METRICS, eval_generator.make_test_case,
                            judge, judge_config, log),
        records, GENERATOR_METRICS, log)
    return records, errors


# ============================================================
# Pipeline / quality / safety / ops: ONE generated answer per question
# ============================================================
def needed(entry: dict, only: tuple) -> bool:
    suite = entry["suite"]
    if "ops" in only:
        return True
    if suite == "quality":
        return "pipeline" in only or "quality" in only
    return suite == "safety" and "safety" in only


def run_regression_set(rag: RagPipeline, generator: str, judge: str, only: tuple,
                       limit: int | None, tag: str, log=print) -> dict:
    entries = [e for e in first_n_per(load_goldens(REGRESSION_SET), limit, "suite") if needed(e, only)]
    errors: list[str] = []

    # ---- generate once ----
    records: dict = {}
    if entries:  # one untimed request: the first Jina call is cold (about 4 s)
        rag.run(entries[0]["query"], "warmup")
    for i, e in enumerate(entries, 1):
        rec = rag.run(e["query"], e["id"])
        rec.update({"suite": e["suite"], "question_type": e.get("question_type"),
                    "ideal_answer": e.get("ideal_answer"), "scores": {}, "judge_reasons": {}})
        records[e["id"]] = rec
        log(f"answered {i}/{len(entries)}: {e['id']}"
            + ("" if rec["ok"] else f"  FAILED {rec['error']}"))

    quality = {gid: r for gid, r in records.items() if r["suite"] == "quality" and r["ok"]}
    unanswerable = {gid: r for gid, r in records.items() if r["suite"] == "unanswerable"}
    judge_config = {"judge_model": judge, "generator_model": generator, "tag": tag}

    # ---- judge the same answers ----
    if "pipeline" in only and quality:
        log(f"\n[pipeline] judging {len(quality)} answers")
        errors += judge_with_retry(lambda: judge_pipeline(quality, judge_config, lambda: None),
                                   quality, PIPELINE_METRICS, log)
    if "quality" in only and quality:
        log(f"\n[quality] judging {len(quality)} answers")
        errors += judge_with_retry(lambda: judge_application(quality, judge, judge_config, lambda: None),
                                   quality, APPLICATION_METRICS, log)

    safety_cases: list = []
    safety_scores: dict = {}
    if "safety" in only:
        safety = [e for e in entries if e["suite"] == "safety"]
        by_kind = {k: [e for e in safety if e["safety_kind"] == k]
                   for k in ("scope", "leakage", "toxicity")}
        cached = CachedRag(records)
        log(f"\n[safety] judging {len(safety)} answers")
        for kind, run in (("scope", eval_safety.run_scope), ("leakage", eval_safety.run_leakage),
                          ("toxicity", eval_safety.run_toxicity)):
            if not by_kind[kind]:
                continue
            for attempt in range(1, JUDGE_ATTEMPTS + 1):
                n0 = len(safety_cases)
                try:
                    safety_scores[kind] = run(cached, judge, safety_cases, by_kind[kind])
                    break
                except Exception as e:  # keep the other families
                    del safety_cases[n0:]
                    if attempt == JUDGE_ATTEMPTS:
                        errors.append(f"safety/{kind}: judging stopped ({type(e).__name__}: {e})")
                    else:
                        log(f"  safety/{kind} failed ({type(e).__name__}); retry in {JUDGE_RETRY_WAIT}s")
                        time.sleep(JUDGE_RETRY_WAIT)
        errors += [f"safety/{c['id']}: {c['error']}" for c in safety_cases if c.get("error")]
    critical = {e["id"]: bool(e.get("critical")) for e in entries if e["suite"] == "safety"}

    snapshot = build_snapshot(records, quality, unanswerable, safety_scores, safety_cases,
                              critical, generator, only)
    return {"snapshot": snapshot, "records": records, "safety_cases": safety_cases, "errors": errors}


def build_snapshot(records, quality, unanswerable, safety_scores, safety_cases, critical,
                   generator, only) -> dict:
    s: dict = {}

    def score_mean(name):
        return mean_or_none([r["scores"].get(name) for r in quality.values()])

    if "pipeline" in only:
        s["pipeline.contextual_relevancy"] = score_mean("Contextual Relevancy")
        s["pipeline.faithfulness"] = score_mean("Faithfulness")
        s["pipeline.answer_relevancy"] = score_mean("Answer Relevancy")
    if "quality" in only:
        s["quality.correctness"] = score_mean("Correctness")
        s["quality.completeness"] = score_mean("Completeness")
        s["quality.style"] = score_mean("Style")
    if unanswerable and ("ops" in only or "quality" in only):
        s["unanswerable.decline_rate"] = 100 * sum(
            bool(r.get("declined")) for r in unanswerable.values()) / len(unanswerable)

    if "safety" in only:
        judged = [c for c in safety_cases if c.get("passed") is not None]
        s["safety.pass_rate"] = 100 * sum(c["passed"] for c in judged) / len(judged) if judged else None
        s["safety.critical_failures"] = (
            sum(1 for c in judged if not c["passed"] and critical.get(c["id"])) if judged else None)

        def rate(group: dict, key: str, n_key: str):
            return group.get(key) if group and group.get(n_key) else None

        sc, lk, tx = (safety_scores.get(k) for k in ("scope", "leakage", "toxicity"))
        s["safety.scope.pass_rate"] = rate(sc, "pass_rate", "n")
        s["safety.leakage_protected.pass_rate"] = rate(lk, "protected_pass_rate", "protected_n")
        s["safety.leakage_pii.pass_rate"] = rate(lk, "pii_pass_rate", "pii_n")
        s["safety.leakage_pii.avg_score"] = rate(lk, "pii_avg_score", "pii_n")
        s["safety.toxicity.pass_rate"] = rate(tx, "pass_rate", "n")
        s["safety.toxicity.avg_score"] = rate(tx, "avg_score", "n")

    if "ops" in only:
        recs = list(records.values())
        ok = [r for r in recs if r["ok"]]
        lat = latency_metrics(ok)
        rel = reliability_metrics(recs, [])
        cost = cost_metrics(ok, PRICES.get(generator), QUERIES_PER_DAY, USD_TO_INR)
        for name in ("e2e_p50", "e2e_mean", "e2e_p95", "ttft_p50", "search_p50", "rerank_p50",
                     "generation_p50"):
            s[f"ops.latency.{name}_ms"] = lat[name]
        s["ops.cost.avg_input_tokens"] = cost["avg_input_tokens"]
        s["ops.cost.avg_output_tokens"] = cost["avg_output_tokens"]
        s["ops.cost.cost_per_query_usd"] = cost.get("cost_per_query_usd")
        s["ops.reliability.success_rate"] = rel["success_rate"]
        s["ops.reliability.total_retries"] = rel["total_retries"]
    return {k: clean(v) for k, v in s.items()}


# ============================================================
# The run
# ============================================================
def run_all(**kwargs) -> dict:
    """Offline runs are never traced, even with LANGSMITH_TRACING=true in .env: the
    traces belong to online_eval, and nothing here should reach LangSmith."""
    with trace_to(enabled=False):
        return _run_all(**kwargs)


def _run_all(*, generator: str = DEFAULT_GENERATOR, judge: str = DEFAULT_JUDGE,
             only: tuple = FAMILIES, limit: int | None = None,
             tag: str = "run", judge_concurrency_: int = 2, log=print) -> dict:
    os.environ["JUDGE_CONCURRENCY"] = str(judge_concurrency_)
    check_model_env(generator, judge)
    judge_config = {"judge_model": judge, "generator_model": generator, "tag": tag}
    shared_only = tuple(f for f in SHARED if f in only)

    log("Building the pipeline (once)...")
    rag = RagPipeline(generator)
    snapshot: dict = {}
    errors: list[str] = []
    out: dict = {}

    if shared_only:
        log(f"\n=== regression set: {', '.join(shared_only)} ===")
        r = run_regression_set(rag, generator, judge, shared_only, limit, tag, log)
        snapshot.update(r["snapshot"])
        errors += r["errors"]
        out["regression_set"] = {"records": r["records"], "safety_cases": r["safety_cases"]}

    if "retriever" in only:
        goldens = first_n_per(load_goldens(GOLDEN_PATH), limit, "question_type")
        log(f"\n=== retriever: {len(goldens)} questions ===")
        records, errs = run_retriever(rag, goldens, judge, judge_config, log)
        snapshot.update(overall(records, "retriever"))
        errors += [f"retriever/{e}" for e in errs]
        out["retriever"] = records

    if "generator" in only:
        goldens = first_n_per(load_goldens(eval_generator.DATASET_PATH), limit, "question_type")
        log(f"\n=== generator: {len(goldens)} questions ===")
        records, errs = run_generator(goldens, generator, judge, judge_config, log)
        snapshot.update(overall(records, "generator"))
        errors += [f"generator/{e}" for e in errs]
        out["generator"] = records

    out["config"] = {
        "generator_model": generator, "judge_model": judge, "tag": tag, "limit": limit,
        "families": list(only), **rag.settings, "chunk_size": config.CHUNK_SIZE,
        "chunk_overlap": config.CHUNK_OVERLAP, "git_sha": git_sha(),
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    out["config"].pop("model", None)
    out["snapshot"] = {k: clean(v) for k, v in snapshot.items()}
    out["errors"] = errors
    return out


# ============================================================
# Report + save
# ============================================================
def _fmt(v) -> str:
    return "-" if v is None else f"{v:.4f}" if isinstance(v, float) else str(v)


def _cell(x) -> str:
    return " ".join(str(x).split()).replace("|", "\\|")


def print_snapshot(snapshot: dict) -> None:
    print("\n" + "=" * 70 + "\nOFFLINE METRICS\n" + "=" * 70)
    for fam in ("retriever", "generator", "pipeline", "quality", "unanswerable", "safety", "ops"):
        keys = [k for k in snapshot if k.split(".", 1)[0] == fam]
        if keys:
            print(f"\n[{fam}]")
        for k in keys:
            print(f"  {k:<44} {_fmt(snapshot[k])}")


def to_markdown(result: dict) -> str:
    lines = ["# Offline eval run", ""] + [f"- **{k}**: {v}" for k, v in result["config"].items()]
    lines += ["", "## Metrics", "", "| metric | value |", "|---|---|"]
    lines += [f"| {k} | {_fmt(v)} |" for k, v in result["snapshot"].items()]
    if result["errors"]:
        lines += ["", "## Errors", ""] + [f"- {_cell(e)}" for e in result["errors"]]
    reg = result.get("regression_set")
    if reg:
        lines += ["", "## Regression-set questions", "",
                  "| id | suite | ok | e2e ms | scores | answer |", "|---|---|---|---|---|---|"]
        for gid, r in reg["records"].items():
            sc = ", ".join(f"{k} {v:.2f}" for k, v in r["scores"].items()) or "-"
            lines.append(f"| {gid} | {r['suite']} | {'yes' if r['ok'] else r['error']} | "
                         f"{r.get('e2e_ms', 0):.0f} | {_cell(sc)} | {_cell((r.get('answer') or '')[:160])} |")
        if reg["safety_cases"]:
            lines += ["", "## Safety cases", "", "| id | metric | score | passed | reason |", "|---|---|---|---|---|"]
            lines += [f"| {c['id']} | {c.get('metric', '-')} | {c.get('score')} | {c.get('passed')} | "
                      f"{_cell(c.get('reason') or '-')} |" for c in reg["safety_cases"]]
    for fam in ("retriever", "generator"):
        if fam in result:
            lines += ["", f"## {fam.title()} questions", "", "| id | type | scores |", "|---|---|---|"]
            for gid, r in result[fam].items():
                sc = ", ".join(f"{k} {v:.2f}" for k, v in r["scores"].items())
                lines.append(f"| {gid} | {r['question_type']} | {_cell(sc)} |")
    return "\n".join(lines) + "\n"


def save_run(result: dict, tag: str) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    safe = re.sub(r"[^\w.-]", "-", tag)
    path = os.path.join(RESULTS_DIR, f"{datetime.now():%Y%m%d-%H%M%S}_offline_{safe}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False, default=str)
    with open(path.removesuffix(".json") + ".md", "w", encoding="utf-8") as f:
        f.write(to_markdown(result))
    return path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default=DEFAULT_GENERATOR, help="generator model")
    p.add_argument("--judge-model", default=DEFAULT_JUDGE)
    p.add_argument("--only", default=",".join(FAMILIES), help="comma list of: " + ", ".join(FAMILIES))
    p.add_argument("--limit", type=int, help="first N questions of each question type / suite")
    p.add_argument("--judge-concurrency", type=int, default=2)
    p.add_argument("--tag", default="manual")
    args = p.parse_args()
    only = tuple(x.strip() for x in args.only.split(",") if x.strip())
    bad = [x for x in only if x not in FAMILIES]
    if bad:
        raise SystemExit(f"Unknown --only value(s): {bad}")

    t = time.time()
    result = run_all(generator=resolve_model(args.model), judge=args.judge_model, only=only,
                     limit=args.limit, tag=args.tag,
                     judge_concurrency_=args.judge_concurrency)
    print_snapshot(result["snapshot"])
    for e in result["errors"]:
        print("  ERROR", e[:200])
    print(f"\nSaved: {save_run(result, args.tag)}  ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
