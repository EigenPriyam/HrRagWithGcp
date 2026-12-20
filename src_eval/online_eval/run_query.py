"""Run ONE question through the pipeline and trace it to LangSmith (the project in
LANGSMITH_PROJECT, the only one used).

  uv run python -m src_eval.online_eval.run_query "How many days of annual leave do I get?"
  uv run python -m src_eval.online_eval.run_query "..." --model groq/openai/gpt-oss-20b

Prints the answer, the stage timings, the trace's run id and, when LangSmith has
ingested it, a link to the trace. The trace has the spans rag_pipeline -> retrieve,
rerank, generate (+ the chat-model call).
"""
import argparse
import sys
import time
import uuid

from src_eval.models import check_model_env
from src_eval.rag import RagPipeline
from src_eval.tracing import PROJECT, git_sha, trace_to, tracing_available

DEFAULT_GENERATOR = "groq/openai/gpt-oss-120b"


def trace_url(run_id: str, attempts: int = 6) -> str | None:
    """LangSmith ingests traces asynchronously, so poll for a few seconds."""
    from langsmith import Client

    client = Client()
    client.flush()
    for _ in range(attempts):
        try:
            return client.read_run(run_id).url
        except Exception:
            time.sleep(2)
    return None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query", help="the question to ask")
    p.add_argument("--model", default=DEFAULT_GENERATOR)
    p.add_argument("--top-k", type=int, default=10)
    p.add_argument("--final-k", type=int, default=5)
    args = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles are cp1252

    if not PROJECT:
        raise SystemExit("LANGSMITH_PROJECT is not set in .env: no project to trace to.")
    if not tracing_available():
        raise SystemExit("LANGSMITH_API_KEY is missing: nothing would be traced.")
    check_model_env(args.model)

    rag = RagPipeline(args.model, top_k=args.top_k, final_k=args.final_k)
    with trace_to(tags=["source:run_query"], metadata={"git_sha": git_sha()}):
        rec = rag.run(args.query, f"q-{uuid.uuid4().hex[:8]}")

    print(f"\nQuestion : {args.query}")
    if rec["ok"]:
        print(f"Answer   : {rec['answer']}\n")
        print(f"Sources  : {', '.join(dict.fromkeys(c['source'] for c in rec['context']))}")
        print(f"Latency  : e2e {rec['e2e_ms']:.0f} ms  (search {rec['search_ms']:.0f}, "
              f"rerank {rec['rerank_ms']:.0f}, generation {rec['generation_ms']:.0f}, "
              f"ttft {rec['ttft_ms']:.0f})")
        print(f"Tokens   : in {rec['input_tokens']}  out {rec['output_tokens']}")
    else:
        print(f"FAILED   : {rec['error']}")

    run_id = rec.get("run_id")
    if not run_id:
        raise SystemExit("No trace was created (tracing is off).")
    print(f"\nProject  : {PROJECT}\nRun id   : {run_id}")
    url = trace_url(run_id)
    print(f"Trace    : {url}" if url else "Trace    : not visible yet; open the project in LangSmith in a minute.")


if __name__ == "__main__":
    main()
