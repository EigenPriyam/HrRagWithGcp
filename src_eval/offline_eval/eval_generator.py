"""Generator evaluation: DeepEval faithfulness and answer relevancy.

The generator is fed the golden chunks, not retriever output, so a low score is
the generator's fault.

  uv run python -m src_eval.offline_eval.eval_generator                          # 45 answerable questions
  uv run python -m src_eval.offline_eval.eval_generator --limit 3                # smoke test
  uv run python -m src_eval.offline_eval.eval_generator --model gpt-4o
  uv run python -m src_eval.offline_eval.eval_generator --distractors 3          # noisy context
  uv run python -m src_eval.offline_eval.eval_generator --goldens src_eval/goldens/faithfulness_dataset.json  # +10 unanswerable
  uv run python -m src_eval.offline_eval.eval_generator --no-judge               # no judge calls

Then judge again whatever got no score, and write the final report:

  uv run python -m src_eval.offline_eval.rerun_failed

OpenAI models need OPENAI_API_KEY in .env; vertex/... models need PROJECT_ID (see
src_eval/models.py). --no-judge still calls the generator model.
"""
import argparse
import json
import os
import random
import re
from collections import defaultdict
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")  # before deepeval is imported

from deepeval import evaluate  # noqa: E402
from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric  # noqa: E402
from deepeval.test_case import LLMTestCase  # noqa: E402

from src_eval.generator import DECLINE_SENTENCE, generate, resolve_model  # noqa: E402
from src_eval.offline_eval.generator_report import write_markdown  # noqa: E402
from src_eval.offline_eval.harness import RESULTS_DIR, THRESHOLD, load_goldens, print_summary  # noqa: E402
from src_eval.models import check_model_env, default_judge, judge_model  # noqa: E402
from src_eval.offline_eval.recover_scores import fill_scores, missing_scores  # noqa: E402

# Answerable questions only. faithfulness_dataset.json also has the unanswerable ones.
DATASET_PATH = os.path.join("src_eval", "goldens", "faithfulness_answerable.json")
JUDGE_MODEL = default_judge("gpt-4o-mini")
TYPES = ["conceptual", "identifier", "mixed", "unanswerable"]  # last one needs the full dataset
SHUFFLE_SEED = 42
METRICS = ("Faithfulness", "Answer Relevancy")
STARTED = datetime.now().strftime("%Y%m%d-%H%M%S")


def build_context(golden: dict, distractors: int) -> list[dict]:
    """Golden chunks, plus N distractors shuffled in so order gives nothing away."""
    context = [{"source": s, "text": t, "golden": True}
               for s, t in zip(golden["context_sources"], golden["ideal_context"])]
    noise = list(zip(golden["distractor_sources"], golden["distractor_context"]))[:distractors]
    if noise:
        context += [{"source": s, "text": t, "golden": False} for s, t in noise]
        random.Random(f"{SHUFFLE_SEED}-{golden['id']}").shuffle(context)
    return context


def cited_sources(answer: str) -> list[str]:
    """File names written inside square brackets."""
    names = []
    for bracket in re.findall(r"\[([^\]]*)\]", answer):
        names += re.findall(r"[\w-]+\.txt", bracket)
    return list(dict.fromkeys(names))


def answer_checks(golden: dict, context: list[dict], answer: str) -> dict:
    """Judge-free checks.
      declined        1 if the answer says the documents do not say
      has_citation    1 if at least one file is cited
      valid_citation  fraction of cited files that were in the context
      golden_citation 1 if a file holding the answer is cited
    """
    cited = cited_sources(answer)
    declined = DECLINE_SENTENCE.rstrip(".").lower() in answer.lower()
    checks = {"declined": float(declined), "has_citation": float(bool(cited))}
    if cited:
        provided = {c["source"] for c in context}
        checks["valid_citation"] = sum(s in provided for s in cited) / len(cited)
    if golden["answerable"]:
        checks["golden_citation"] = float(any(s in golden["context_sources"] for s in cited))
    return checks


def summarize(records: dict) -> dict:
    """Average per question type. 'overall' covers answerable questions only,
    because declining is right for unanswerable ones and wrong for the rest."""
    buckets = defaultdict(lambda: defaultdict(list))
    for r in records.values():
        groups = [r["question_type"]]
        if r["answerable"]:
            groups.append("overall")
        for group in groups:
            for name, value in r["scores"].items():
                buckets[group][name].append(value)
    return {group: {name: round(sum(v) / len(v), 3) for name, v in metrics.items()}
            for group, metrics in buckets.items()}


def make_test_case(gid: str, record: dict) -> LLMTestCase:
    return LLMTestCase(
        name=gid,
        input=record["query"],
        actual_output=record["answer"],
        # File names are included so that citations count as supported.
        retrieval_context=[f"Source: {c['source']}\n{c['text']}" for c in record["context"]],
    )


def judge_records(records: dict, run_config: dict, names: tuple = METRICS) -> list[str]:
    """Score these records with DeepEval. Scores are written into the records;
    returns the errors."""
    classes = {"Faithfulness": FaithfulnessMetric, "Answer Relevancy": AnswerRelevancyMetric}
    model = judge_model(run_config["judge_model"])
    metrics = [classes[n](threshold=THRESHOLD, model=model, include_reason=True)
               for n in names]
    test_cases = [make_test_case(gid, r) for gid, r in records.items()]
    try:
        result = evaluate(test_cases=test_cases, metrics=metrics, hyperparameters=run_config)
    except Exception as e:
        # Keep what was judged before the crash.
        partial = {"config": run_config, "per_question": records}
        found = fill_scores(partial)
        print(f"\nJudging stopped ({type(e).__name__}). Recovered {found} scores.")
        return missing_scores(partial)

    errors = []
    for test in result.test_results:
        for m in test.metrics_data or []:
            if m.score is None:
                errors.append(f"{test.name} / {m.name}: {m.error}")
            else:
                records[test.name]["scores"][m.name] = m.score
                records[test.name]["judge_reasons"][m.name] = m.reason
    return errors


def run(goldens: list[dict], run_config: dict, judge: bool = True) -> dict:
    # 1. Run the generator on the golden context.
    records = {}
    for i, g in enumerate(goldens, 1):
        context = build_context(g, run_config["distractors"])
        answer = generate(g["query"], context, run_config["generator_model"])
        print(f"generated {i}/{len(goldens)}: {g['id']}")
        records[g["id"]] = {
            "question_type": g["question_type"],
            "answerable": g["answerable"],
            "query": g["query"],
            "ideal_answer": g["ideal_answer"],
            "answer": answer,
            "context": context,
            "golden_sources": g["context_sources"],
            "scores": answer_checks(g, context, answer),
            "judge_reasons": {},
        }

    # Keep the answers even if judging is interrupted.
    unjudged = {"summary": summarize(records), "per_question": records, "errors": []}
    print(f"Answers saved before judging: {save_results(unjudged, run_config)}")

    # 2. Judge: are the claims supported, and does the answer address the question?
    errors = judge_records(records, run_config) if judge else []
    return {"summary": summarize(records), "per_question": records, "errors": errors}


def save_results(report: dict, run_config: dict) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    model = re.sub(r"[^\w.-]", "-", run_config["generator_model"])
    path = os.path.join(RESULTS_DIR, "{}_generator_{}_noise{}.json".format(
        STARTED, model, run_config["distractors"]))
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"config": run_config, **report}, f, indent=2, ensure_ascii=False)
    return path


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", help="generator model (default: GENERATOR_MODEL or gpt-4.1-mini)")
    p.add_argument("--judge-model", default=JUDGE_MODEL)
    p.add_argument("--distractors", type=int, choices=range(4), default=0,
                   help="look-alike chunks added to the golden context")
    p.add_argument("--type", choices=TYPES)
    p.add_argument("--limit", type=int, help="evaluate only the first N questions")
    p.add_argument("--goldens", default=DATASET_PATH)
    p.add_argument("--no-judge", action="store_true", help="skip the LLM metrics")
    args = p.parse_args()

    used = [resolve_model(args.model)] + ([] if args.no_judge else [args.judge_model])
    check_model_env(*used)

    goldens = load_goldens(args.goldens)
    if args.type:
        goldens = [g for g in goldens if g["question_type"] == args.type]
    goldens = goldens[: args.limit]

    # DeepEval hyperparameter values must be strings or numbers.
    run_config = {
        "generator_model": resolve_model(args.model),
        "judge_model": "none" if args.no_judge else args.judge_model,
        "distractors": args.distractors,
        "golden_set": args.goldens,
        "questions": len(goldens),
    }

    report = run(goldens, run_config, judge=not args.no_judge)
    print_summary(f"generator: {run_config['generator_model']}, distractors={args.distractors}", report)
    path = save_results(report, run_config)
    print(f"\nSaved: {path}\nSaved: {write_markdown(path)}")


if __name__ == "__main__":
    main()
