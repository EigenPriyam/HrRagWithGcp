"""Watch the LangSmith project and score every NEW trace with DeepEval.

Only traces that start after this script starts are scored; older ones are ignored.
For each new, finished, non-declined trace it computes

  Faithfulness, Answer Relevancy, Contextual Relevancy      (same judge code as the offline evals)

and sends them to the trace as feedback keys deepeval_faithfulness,
deepeval_answer_relevancy and deepeval_contextual_relevancy (score 0-1, the judge's
reason as the comment).

  uv run python -m src_eval.online_eval.score_traces              # watch until Ctrl+C
  uv run python -m src_eval.online_eval.score_traces --once 2     # score 2 new traces, then exit

Then, in another terminal:  uv run python -m src_eval.online_eval.run_query "..."

The judge is the free Gemini model, throttled to ~13 requests a minute (src_eval/models.py);
one trace costs roughly 12-15 judge calls, so expect about a minute per trace. Do not run
it together with offline_eval.run_all: both would share one free quota.
"""
import argparse
import os
import time
from datetime import datetime, timezone

# Imported first: it loads .env and sets DeepEval's timeouts before deepeval is imported.
from src_eval.offline_eval.eval_pipeline import judge as judge_pipeline  # noqa: E402

from src_eval.generator import DECLINE_SENTENCE  # noqa: E402
from src_eval.models import check_model_env  # noqa: E402
from src_eval.tracing import PROJECT, trace_to, tracing_available  # noqa: E402

DEFAULT_JUDGE = "gemini/gemini-3.5-flash-lite"
FEEDBACK_KEYS = {
    "Faithfulness": "deepeval_faithfulness",
    "Answer Relevancy": "deepeval_answer_relevancy",
    "Contextual Relevancy": "deepeval_contextual_relevancy",
}
JUDGE_ATTEMPTS = 3
JUDGE_RETRY_WAIT = 20  # seconds; free-tier judges answer 503 "high demand" in bursts


def new_roots(client, since: datetime) -> list:
    """Finished, error-free rag_pipeline traces that started after `since`."""
    runs = client.list_runs(project_name=PROJECT, is_root=True, start_time=since)
    roots = [r for r in runs if r.name == "rag_pipeline" and r.end_time is not None
             and not r.error and (r.outputs or {}).get("answer") is not None]
    return sorted(roots, key=lambda r: r.start_time)


def retrieved_context(client, root) -> list[dict]:
    """The chunks the generator saw: outputs of the trace's `rerank` span."""
    for child in client.list_runs(project_name=PROJECT, trace_id=root.trace_id,
                                  filter='eq(name, "rerank")'):
        docs = (child.outputs or {}).get("documents") or []
        return [{"source": (d.get("metadata") or {}).get("source"), "text": d.get("page_content", "")}
                for d in docs]
    return []


def already_scored(client, run_id) -> set[str]:
    return {f.key for f in client.list_feedback(run_ids=[run_id], feedback_key=list(FEEDBACK_KEYS.values()))}


def score_batch(client, batch: list, judge: str, log=print) -> None:
    """Judge a batch of traces and send each metric's feedback as soon as it is scored."""
    records, sent = {}, set()
    for root in batch:
        done = already_scored(client, root.id)
        records[str(root.id)] = {
            "query": (root.inputs or {}).get("query", ""), "answer": root.outputs["answer"],
            "context": retrieved_context(client, root), "scores": {}, "judge_reasons": {},
            "skip": {n for n, k in FEEDBACK_KEYS.items() if k in done},
        }
    for rid, r in list(records.items()):
        if len(r.pop("skip")) == len(FEEDBACK_KEYS):
            del records[rid]
            log(f"  {rid[:8]} already scored, skipped")
        elif not r["context"]:
            del records[rid]
            log(f"  {rid[:8]} has no rerank span, skipped")
    if not records:
        return

    def send() -> None:
        for rid, r in records.items():
            for metric, key in FEEDBACK_KEYS.items():
                if metric in r["scores"] and (rid, metric) not in sent:
                    client.create_feedback(run_id=rid, key=key, score=r["scores"][metric],
                                           comment=r["judge_reasons"].get(metric),
                                           feedback_source_type="model",
                                           source_info={"tool": "deepeval", "judge_model": judge})
                    sent.add((rid, metric))

    run_config = {"judge_model": judge, "project": PROJECT, "source": "online"}
    errors = []
    for attempt in range(1, JUDGE_ATTEMPTS + 1):
        errors = judge_pipeline(records, run_config, send)   # skips what is already scored
        send()
        if all(m in r["scores"] for r in records.values() for m in FEEDBACK_KEYS):
            errors = []
            break
        if attempt < JUDGE_ATTEMPTS:
            log(f"  some metrics not scored; retry {attempt}/{JUDGE_ATTEMPTS - 1} in {JUDGE_RETRY_WAIT}s")
            time.sleep(JUDGE_RETRY_WAIT)

    for rid, r in records.items():
        shown = "  ".join(f"{FEEDBACK_KEYS[m].removeprefix('deepeval_')}={r['scores'][m]:.2f}"
                          if m in r["scores"] else f"{FEEDBACK_KEYS[m].removeprefix('deepeval_')}=-"
                          for m in FEEDBACK_KEYS)
        log(f"  {rid[:8]}  {shown}  | {r['query'][:50]}")
    for e in errors:
        log(f"  ERROR {e[:200]}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--judge-model", default=DEFAULT_JUDGE)
    p.add_argument("--poll", type=int, default=15, help="seconds between checks for new traces")
    p.add_argument("--once", type=int, metavar="N", help="exit after scoring N new traces")
    p.add_argument("--judge-concurrency", type=int, default=2)
    args = p.parse_args()

    if not PROJECT:
        raise SystemExit("LANGSMITH_PROJECT is not set in .env.")
    if not tracing_available():
        raise SystemExit("LANGSMITH_API_KEY is missing.")
    os.environ["JUDGE_CONCURRENCY"] = str(args.judge_concurrency)
    check_model_env(args.judge_model)

    from langsmith import Client

    client = Client()
    since = datetime.now(timezone.utc)
    seen: set = set()      # traces handled in this session (scored, declined or failed)
    scored = 0
    print(f"Watching project '{PROJECT}' for traces after {since:%H:%M:%S} UTC. Ctrl+C to stop.")

    # Judge calls must not create traces of their own, or they would be scored in turn.
    with trace_to(enabled=False):
        try:
            while args.once is None or scored < args.once:
                pending = [r for r in new_roots(client, since) if r.id not in seen]
                batch = []
                for r in pending:
                    if args.once is not None and scored + len(batch) >= args.once:
                        break                      # leave the rest unseen; --once is full
                    seen.add(r.id)
                    if DECLINE_SENTENCE in (r.outputs or {}).get("answer", ""):
                        print(f"  {str(r.id)[:8]} declined answer, skipped | {(r.inputs or {}).get('query', '')[:50]}")
                    else:
                        batch.append(r)
                if batch:
                    print(f"\n{len(batch)} new trace(s)")
                    score_batch(client, batch, args.judge_model)
                    scored += len(batch)
                else:
                    time.sleep(args.poll)
        except KeyboardInterrupt:
            print("\nStopped.")
    print(f"Scored {scored} trace(s) this session.")


if __name__ == "__main__":
    main()
