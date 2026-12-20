"""Operational evals, merged: LATENCY, COST, RELIABILITY.

They answer "can the HR assistant run quickly, cheaply and reliably?", not "are the
answers good?". No golden answers and no judge: these are measurements. Each live
request runs the real pipeline once, streamed, and records everything at the same
time: stage timings, time to first token, token usage and errors. Latency, cost and
reliability are then derived from the same samples.

Pipeline (same defaults as eval_pipeline): hybrid search top_k 10 -> jina-reranker-v3.5
-> final_k 5 -> generate. Stages timed: embed+search, rerank, generation.

Question set (15): 4 simple + 4 medium + 4 complex answerable questions + 3 unanswerable.
  simple  = identifier questions    medium = conceptual    complex = mixed

  uv run python -m src_eval.offline_eval.eval_operational --model gpt-4.1-mini
  uv run python -m src_eval.offline_eval.eval_operational --model vertex/gemini-3.8-flash \
      --price-in 0.30 --price-cached 0.03 --price-out 2.50

Prices are USD per 1M tokens. gpt-4.1-mini is built in; any other model needs the three
--price-* flags (check the provider's pricing page), otherwise cost is reported as
"unpriced". No SLO or budget is enforced until you pass --slo-p95-ms, --slo-ttft-p95-ms
or --budget-per-query-usd: run once, read the numbers, then set them.
"""
import argparse
import json
import logging
import math
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from src_eval import config  # loads .env
from src_eval.generator import DECLINE_SENTENCE, build_messages, get_llm, resolve_model
from src_eval.offline_eval.harness import RESULTS_DIR, load_goldens
from src_eval.models import check_model_env
from src_eval.reranker import rerank
from src_eval.vector_store import SEARCH_TYPES, get_retriever, load_vector_store

ANSWERABLE_PATH = os.path.join("src_eval", "goldens", "faithfulness_answerable.json")
UNANSWERABLE_PATH = os.path.join("src_eval", "goldens", "unanswerable_questions.json")
TIERS = {"simple": "identifier", "medium": "conceptual", "complex": "mixed"}
TOP_K, FINAL_K, RERANKER_MODEL = 10, 5, "jina-reranker-v3.5"
STAGE_RETRIES = 3          # attempts per retrieval stage (search, rerank)

# USD per 1M tokens: (input, cached input, output)
PRICES = {"gpt-4.1-mini": (0.40, 0.10, 1.60)}


# ============================================================
# Helpers
# ============================================================
def percentile(values, p):
    """Linear interpolation, same as numpy.percentile."""
    s = sorted(v for v in values if not math.isnan(v))
    if not s:
        return float("nan")
    k = (len(s) - 1) * p / 100
    lo, hi = math.floor(k), math.ceil(k)
    return s[lo] if lo == hi else s[lo] * (hi - k) + s[hi] * (k - lo)


def mean(values):
    values = [v for v in values if not math.isnan(v)]
    return sum(values) / len(values) if values else float("nan")


def stats(values):
    return {"n": len([v for v in values if not math.isnan(v)]), "mean": mean(values),
            "p50": percentile(values, 50), "p95": percentile(values, 95),
            "p99": percentile(values, 99), "min": min(values, default=float("nan")),
            "max": max(values, default=float("nan"))}


class OpenAIRetryCounter(logging.Handler):
    """The OpenAI SDK retries 429/5xx inside the client and logs 'Retrying request'.
    Counting those log lines is the only way to see retries that would otherwise
    look like a plain success."""
    count = 0

    def emit(self, record):
        if "Retrying request" in record.getMessage():
            OpenAIRetryCounter.count += 1


_timing = threading.local()


class TimedQueryEmbedder:
    """Wraps the store's dense or sparse embedder and adds the time spent in
    embed_query to a per-thread counter, so one retriever.invoke() can be split
    into embedding time and Qdrant time without touching the library."""

    def __init__(self, inner, key):
        self._inner, self._key = inner, key

    def embed_query(self, *a, **kw):
        t = time.perf_counter()
        try:
            return self._inner.embed_query(*a, **kw)
        finally:
            _timing.acc[self._key] = _timing.acc.get(self._key, 0.0) + (time.perf_counter() - t) * 1000

    def __getattr__(self, name):
        return getattr(self._inner, name)


def error_label(stage: str, e: Exception) -> str:
    status = getattr(getattr(e, "response", None), "status_code", None) or getattr(e, "status_code", None)
    return f"{stage}:{status or type(e).__name__}"


# ============================================================
# One live request, fully instrumented
# ============================================================
class Pipeline:
    """retrieve -> rerank -> generate (streamed), with timings and token usage."""

    def __init__(self, model, search_type, top_k, final_k, thinking=None):
        config.check_env()
        config.RERANKER_MODEL_NAME = RERANKER_MODEL
        collection = config.collection_name(config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        store = load_vector_store(collection, search_type)
        if store._embeddings is not None:          # Jina dense query embedding (HTTP)
            store._embeddings = TimedQueryEmbedder(store._embeddings, "dense_ms")
        if store._sparse_embeddings is not None:   # BM25 query embedding (local)
            store._sparse_embeddings = TimedQueryEmbedder(store._sparse_embeddings, "sparse_ms")
        self.base = get_retriever(store, k=top_k)
        self.final_k = final_k
        self.model = model
        self.llm = get_llm(model, thinking)

    def _search(self, query, rec):
        """One attempt: total time, split into dense embed, sparse embed, Qdrant."""
        _timing.acc = {}
        t = time.perf_counter()
        docs = self.base.invoke(query)
        total = (time.perf_counter() - t) * 1000
        dense, sparse = _timing.acc.get("dense_ms", 0.0), _timing.acc.get("sparse_ms", 0.0)
        rec.update({"dense_embed_ms": dense, "sparse_embed_ms": sparse,
                    "qdrant_ms": max(total - dense - sparse, 0.0)})
        return docs

    def _retry(self, stage, fn, rec):
        for attempt in range(1, STAGE_RETRIES + 1):
            try:
                return fn()
            except Exception as e:
                if attempt == STAGE_RETRIES:
                    rec["error"] = error_label(stage, e)
                    raise
                rec["retries"][stage] += 1
                time.sleep(2 * attempt)

    def run(self, q: dict) -> dict:
        rec = {"id": q["id"], "tier": q["tier"], "query": q["query"], "ok": False,
               "error": None, "retries": {"search": 0, "rerank": 0}}
        t0 = time.perf_counter()
        try:
            cands = self._retry("search", lambda: self._search(q["query"], rec), rec)
            t1 = time.perf_counter()
            docs = self._retry("rerank", lambda: rerank(q["query"], cands, top_n=self.final_k), rec)
            t2 = time.perf_counter()
            context = [{"source": d.metadata.get("source"), "text": d.page_content} for d in docs]

            first, agg = None, None
            try:
                for chunk in self.llm.stream(build_messages(q["query"], context)):
                    if first is None and chunk.text:
                        first = time.perf_counter()
                    agg = chunk if agg is None else agg + chunk
            except Exception as e:
                rec["error"] = error_label("generate", e)
                raise
            t3 = time.perf_counter()
        except Exception as e:
            rec["error"] = rec["error"] or error_label("pipeline", e)
            rec["e2e_ms"] = (time.perf_counter() - t0) * 1000
            return rec

        answer = (agg.text if agg is not None else "") or ""
        usage = (agg.usage_metadata if agg is not None else None) or {}
        details = usage.get("input_token_details") or {}
        out_tokens = usage.get("output_tokens", 0)
        reasoning = (usage.get("output_token_details") or {}).get("reasoning", 0) or 0
        rec.update({
            "ok": bool(answer.strip()),
            "error": None if answer.strip() else "generate:empty_answer",
            "answer": answer,
            "declined": DECLINE_SENTENCE in answer,
            "search_ms": (t1 - t0) * 1000,
            "rerank_ms": (t2 - t1) * 1000,
            "generation_ms": (t3 - t2) * 1000,
            "ttft_ms": (first - t0) * 1000 if first else float("nan"),
            "e2e_ms": (t3 - t0) * 1000,
            "input_tokens": usage.get("input_tokens", 0),
            "output_tokens": out_tokens,
            "cached_tokens": details.get("cache_read", 0) or 0,
            "reasoning_tokens": reasoning,
            "ms_per_output_token": (t3 - t2) * 1000 / out_tokens if out_tokens else float("nan"),
            "answer_len": len(answer),
        })
        return rec


def pick_questions(per_tier: int, n_unanswerable: int) -> list[dict]:
    """First N of each type in file order, so every run uses the same questions."""
    answerable = load_goldens(ANSWERABLE_PATH)
    qs = []
    for tier, qtype in TIERS.items():
        qs += [{"id": g["id"], "tier": tier, "query": g["query"]}
               for g in answerable if g["question_type"] == qtype][:per_tier]
    qs += [{"id": g["id"], "tier": "unanswerable", "query": g["query"]}
           for g in load_goldens(UNANSWERABLE_PATH)[:n_unanswerable]]
    return qs


# ============================================================
# Metrics
# ============================================================
def cost_of(rec, prices):
    p_in, p_cached, p_out = prices
    uncached = max(rec["input_tokens"] - rec["cached_tokens"], 0)
    return (uncached * p_in + rec["cached_tokens"] * p_cached + rec["output_tokens"] * p_out) / 1e6


def latency_metrics(ok):
    m = {}
    for key, name in [("e2e_ms", "e2e"), ("ttft_ms", "ttft"), ("search_ms", "search"),
                      ("dense_embed_ms", "dense_embed"), ("sparse_embed_ms", "sparse_embed"),
                      ("qdrant_ms", "qdrant"), ("rerank_ms", "rerank"), ("generation_ms", "generation"),
                      ("ms_per_output_token", "ms_per_token")]:
        s = stats([r[key] for r in ok])
        m.update({f"{name}_p50": s["p50"], f"{name}_p95": s["p95"], f"{name}_mean": s["mean"]})
    m["e2e_p99"] = percentile([r["e2e_ms"] for r in ok], 99)
    m["avg_answer_len"] = mean([r["answer_len"] for r in ok])
    return m


def cost_metrics(ok, prices, queries_per_day, usd_to_inr):
    m = {"avg_input_tokens": mean([r["input_tokens"] for r in ok]),
         "avg_output_tokens": mean([r["output_tokens"] for r in ok]),
         "avg_cached_tokens": mean([r["cached_tokens"] for r in ok]),
         "avg_reasoning_tokens": mean([r["reasoning_tokens"] for r in ok]),
         "queries_per_day": queries_per_day}
    if not prices:
        m["priced"] = False
        return m
    costs = [cost_of(r, prices) for r in ok]
    avg = mean(costs)
    out_cost = mean([r["output_tokens"] * prices[2] / 1e6 for r in ok])
    m.update({"priced": True, "cost_per_query_usd": avg, "cost_per_query_inr": avg * usd_to_inr,
              "cost_min_usd": min(costs), "cost_max_usd": max(costs),
              "output_cost_share_pct": 100 * out_cost / avg if avg else 0.0,
              "daily_usd": avg * queries_per_day, "monthly_usd": avg * queries_per_day * 30,
              "monthly_inr": avg * queries_per_day * 30 * usd_to_inr})
    return m


def reliability_metrics(seq, conc):
    def rates(recs):
        n = len(recs) or 1
        return {"requests": len(recs),
                "success_rate": 100 * sum(r["ok"] for r in recs) / n,
                "error_rate": 100 * sum(not r["ok"] for r in recs) / n,
                "needed_retry_pct": 100 * sum(sum(r["retries"].values()) > 0 for r in recs) / n,
                "total_retries": sum(sum(r["retries"].values()) for r in recs)}

    m = rates(seq)
    errors = {}
    for r in seq + conc:
        if r["error"]:
            errors[r["error"]] = errors.get(r["error"], 0) + 1
    m["error_types"] = errors
    answered = [r for r in seq if r["ok"]]
    m["decline_rate"] = 100 * sum(r["declined"] for r in answered) / len(answered) if answered else 0.0
    if conc:
        c = rates(conc)
        m["concurrent_requests"] = c["requests"]
        m["concurrent_success_rate"] = c["success_rate"]
        m["concurrent_needed_retry_pct"] = c["needed_retry_pct"]
        ok = [r["e2e_ms"] for r in conc if r["ok"]]
        m["concurrent_e2e_p50"] = percentile(ok, 50)
        m["concurrent_e2e_max"] = max(ok, default=float("nan"))
    m["openai_sdk_retries"] = OpenAIRetryCounter.count
    return m


# ============================================================
# Report
# ============================================================
def build_report(cfg, lat, cost, rel, ok, args) -> list[str]:
    L = []
    w = L.append
    w("=" * 78)
    w(f"OPERATIONAL EVAL   model={cfg['model']}   thinking={cfg['thinking'] or 'model default'}   questions={cfg['questions']}   "
      f"sequential runs={rel['requests']}")
    w("=" * 78)
    w("LATENCY (ms, single user, warmup discarded)")
    w(f"{'stage':<18}{'mean':>9}{'p50':>9}{'p95':>9}")
    for label, key in [("end-to-end", "e2e"), ("time to 1st token", "ttft"), ("embed+search", "search"),
                       ("  dense embed", "dense_embed"), ("  sparse embed", "sparse_embed"),
                       ("  qdrant query", "qdrant"), ("rerank (Jina)", "rerank"), ("generation", "generation")]:
        w(f"{label:<18}{lat[key + '_mean']:9.0f}{lat[key + '_p50']:9.0f}{lat[key + '_p95']:9.0f}")
    w(f"end-to-end p99 = {lat['e2e_p99']:.0f} ms | {lat['ms_per_token_p50']:.1f} ms per output token (p50) "
      f"| avg answer {lat['avg_answer_len']:.0f} chars")
    w("")
    w(f"{'tier':<14}{'n':>4}{'e2e p50':>10}{'ttft p50':>10}{'out tok':>9}" + ("  cost/query" if cost["priced"] else ""))
    for tier in [*TIERS, "unanswerable"]:
        rs = [r for r in ok if r["tier"] == tier]
        if not rs:
            continue
        line = (f"{tier:<14}{len(rs):>4}{percentile([r['e2e_ms'] for r in rs], 50):10.0f}"
                f"{percentile([r['ttft_ms'] for r in rs], 50):10.0f}{mean([r['output_tokens'] for r in rs]):9.0f}")
        if cost["priced"]:
            line += f"  ${mean([cost_of(r, cfg['prices']) for r in rs]):.6f}"
        w(line)
    for name, val, limit in [("full answer", lat["e2e_p95"], args.slo_p95_ms),
                             ("first token", lat["ttft_p95"], args.slo_ttft_p95_ms)]:
        if limit:
            w(f"SLO {name} p95 <= {limit} ms -> {val:.0f} ms [{'PASS' if val <= limit else 'FAIL'}]")
        else:
            w(f"SLO {name}: not set (p95 = {val:.0f} ms) -> pick one from this run")
    w("")
    w("=" * 78)
    w(f"COST (USD per 1M tokens in/cached/out = {cfg['prices'] or 'UNPRICED'})")
    w(f"avg input tokens {cost['avg_input_tokens']:.0f} ({cost['avg_cached_tokens']:.0f} cached) | "
      f"avg output tokens {cost['avg_output_tokens']:.0f} "
      f"(of which thinking {cost['avg_reasoning_tokens']:.0f}; the visible answer is the rest)")
    if cost["priced"]:
        w(f"cost / query   ${cost['cost_per_query_usd']:.6f}  (Rs {cost['cost_per_query_inr']:.4f})   "
          f"min/max ${cost['cost_min_usd']:.6f}/${cost['cost_max_usd']:.6f}")
        w(f"output share   {cost['output_cost_share_pct']:.0f}% of cost")
        w(f"projection @ {cost['queries_per_day']}/day: ${cost['daily_usd']:.2f}/day, "
          f"${cost['monthly_usd']:.2f}/month (Rs {cost['monthly_inr']:.0f}/month)")
        if args.budget_per_query_usd:
            ok_b = cost["cost_per_query_usd"] <= args.budget_per_query_usd
            w(f"BUDGET cost/query <= ${args.budget_per_query_usd} -> [{'PASS' if ok_b else 'FAIL'}]")
        else:
            w("BUDGET: not set -> pick one from this run")
    else:
        w("cost not computed: pass --price-in, --price-cached, --price-out for this model")
    w("Jina rerank and Qdrant are not in this cost (LLM tokens only).")
    w("")
    w("=" * 78)
    w("RELIABILITY")
    w(f"sequential: {rel['requests']} requests | success {rel['success_rate']:.1f}% | "
      f"error {rel['error_rate']:.1f}% | needed a retry {rel['needed_retry_pct']:.1f}% "
      f"({rel['total_retries']} stage retries)")
    if "concurrent_requests" in rel:
        w(f"concurrent x{args.concurrency}: {rel['concurrent_requests']} requests | "
          f"success {rel['concurrent_success_rate']:.1f}% | needed a retry {rel['concurrent_needed_retry_pct']:.1f}% | "
          f"e2e p50 {rel['concurrent_e2e_p50']:.0f} ms, max {rel['concurrent_e2e_max']:.0f} ms")
    w(f"decline rate {rel['decline_rate']:.1f}% (3 of 15 questions are unanswerable, about 20% expected)")
    w(f"OpenAI SDK internal retries: {rel['openai_sdk_retries']} (Gemini retries are not visible)")
    w(f"errors: {rel['error_types'] or 'none'}")
    w("=" * 78)
    return L


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", help="generator model (default: GENERATOR_MODEL or gpt-4.1-mini)")
    p.add_argument("--thinking", choices=["minimal", "low", "medium", "high"],
                   help="Gemini 3+ thinking level (default: the model's own, which is high)")
    p.add_argument("--search-type", choices=list(SEARCH_TYPES), default="hybrid")
    p.add_argument("--top-k", type=int, default=TOP_K)
    p.add_argument("--final-k", type=int, default=FINAL_K)
    p.add_argument("--per-tier", type=int, default=4, help="answerable questions per tier")
    p.add_argument("--unanswerable", type=int, default=3)
    p.add_argument("--repeats", type=int, default=3, help="sequential runs per question")
    p.add_argument("--warmup", type=int, default=2, help="discarded runs before measuring")
    p.add_argument("--concurrency", type=int, default=5)
    p.add_argument("--skip-concurrent", action="store_true")
    p.add_argument("--queries-per-day", type=int, default=5000)
    p.add_argument("--usd-to-inr", type=float, default=88.0)
    p.add_argument("--price-in", type=float, help="USD per 1M uncached input tokens")
    p.add_argument("--price-cached", type=float, help="USD per 1M cached input tokens")
    p.add_argument("--price-out", type=float, help="USD per 1M output tokens")
    p.add_argument("--slo-p95-ms", type=float)
    p.add_argument("--slo-ttft-p95-ms", type=float)
    p.add_argument("--budget-per-query-usd", type=float)
    args = p.parse_args()

    model = resolve_model(args.model)
    check_model_env(model)
    prices = PRICES.get(model)
    if None not in (args.price_in, args.price_cached, args.price_out):
        prices = (args.price_in, args.price_cached, args.price_out)
    elif any(v is not None for v in (args.price_in, args.price_cached, args.price_out)):
        raise SystemExit("Pass all three of --price-in, --price-cached, --price-out.")

    logging.getLogger("openai").addHandler(OpenAIRetryCounter())
    logging.getLogger("openai").setLevel(logging.INFO)

    questions = pick_questions(args.per_tier, args.unanswerable)
    if args.thinking and not model.startswith("vertex/"):
        print("WARNING: --thinking only applies to vertex/ (Gemini) models; ignored.")
        args.thinking = None
    pipeline = Pipeline(model, args.search_type, args.top_k, args.final_k, args.thinking)

    print(f"[warmup] {args.warmup} discarded runs...")
    for i in range(args.warmup):
        pipeline.run(questions[i % len(questions)])
    OpenAIRetryCounter.count = 0  # warmup retries are not measured

    seq = []
    print(f"[sequential] {len(questions)} questions x {args.repeats} repeats...")
    for rep in range(args.repeats):
        for q in questions:
            r = pipeline.run(q)
            seq.append(r)
            print(f"  {rep + 1}/{args.repeats} {q['id']:<24} {'ok' if r['ok'] else 'FAIL ' + str(r['error']):<22}"
                  f"e2e={r['e2e_ms']:.0f}ms")

    conc = []
    if not args.skip_concurrent:
        print(f"[concurrent] {len(questions)} requests, {args.concurrency} workers...")
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            conc = list(pool.map(pipeline.run, questions))

    ok = [r for r in seq if r["ok"]]
    if not ok:
        raise SystemExit("No request succeeded, nothing to measure. Errors: "
                         f"{sorted({r['error'] for r in seq if r['error']})}")
    if all(r["input_tokens"] == 0 for r in ok):
        print("WARNING: the model reported no token usage, so cost will read zero.")

    lat = latency_metrics(ok)
    cost = cost_metrics(ok, prices, args.queries_per_day, args.usd_to_inr)
    rel = reliability_metrics(seq, conc)
    cfg = {"model": model, "thinking": args.thinking, "questions": len(questions), "prices": prices, "search_type": args.search_type,
           "top_k": args.top_k, "final_k": args.final_k, "reranker_model": RERANKER_MODEL,
           "repeats": args.repeats, "warmup": args.warmup, "concurrency": args.concurrency,
           "queries_per_day": args.queries_per_day}

    report = build_report(cfg, lat, cost, rel, ok, args)
    print("\n" + "\n".join(report))

    snapshot = {}
    for prefix, m in (("latency", lat), ("cost", cost), ("reliability", rel)):
        snapshot.update({f"{prefix}.{k}": v for k, v in m.items() if not isinstance(v, dict)})
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_model = re.sub(r"[^\w.-]", "-", model)
    base = os.path.join(RESULTS_DIR, f"{stamp}_ops_{safe_model}{'_think-' + args.thinking if args.thinking else ''}_q{len(questions)}")
    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump({"config": cfg, "snapshot": snapshot, "error_types": rel["error_types"],
                   "sequential": seq, "concurrent": conc}, f, indent=2, ensure_ascii=False, default=str)
    with open(base + ".md", "w", encoding="utf-8") as f:
        f.write("# Operational eval\n\n```text\n" + "\n".join(report) + "\n```\n")
    print(f"\nSaved: {base}.json\nSaved: {base}.md")


if __name__ == "__main__":
    main()
