"""The RAG pipeline under test, traced with LangSmith: retrieve -> rerank -> generate.

One call to RagPipeline.run() returns a record with the answer, the context, stage
timings, time to first token, token usage and any error, and writes a trace:

  rag_pipeline            root, chain   question, answer, sources
    retrieve              retriever     the searched chunks
    rerank                tool          the kept chunks with their scores
    generate              chain         streamed answer, TTFT, token usage
      (the chat-model call is traced automatically as a child llm run)

The offline regression suite and the online replay both call this class, so a trace
looks the same wherever it came from. Tracing is switched on or off by the caller
(tracing.trace_to); this module only marks the spans.
"""
import threading
import time

from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree

from src_eval import config
from src_eval.generator import DECLINE_SENTENCE, build_messages, get_llm
from src_eval.reranker import rerank
from src_eval.vector_store import get_retriever, load_vector_store

STAGE_RETRIES = 3
RERANKER_MODEL = "jina-reranker-v3.5"

_timing = threading.local()


class TimedQueryEmbedder:
    """Adds the time spent in embed_query to a per-thread counter, so one search can
    be split into embedding time and Qdrant time without touching the library."""

    def __init__(self, inner, key):
        self._inner, self._key = inner, key

    def embed_query(self, *a, **kw):
        t = time.perf_counter()
        try:
            return self._inner.embed_query(*a, **kw)
        finally:
            acc = getattr(_timing, "acc", None)
            if acc is not None:
                acc[self._key] = acc.get(self._key, 0.0) + (time.perf_counter() - t) * 1000

    def __getattr__(self, name):
        return getattr(self._inner, name)


def error_label(stage: str, e: Exception) -> str:
    status = getattr(getattr(e, "response", None), "status_code", None) or getattr(e, "status_code", None)
    return f"{stage}:{status or type(e).__name__}"


def _only(*keys):
    """process_inputs for a method: log just these arguments, not `self` or the record."""
    return lambda inputs: {k: v for k, v in inputs.items() if k in keys}


def _docs_out(docs):
    return {"documents": [{"page_content": d.page_content, "metadata": dict(d.metadata)}
                          for d in docs]}


class RagPipeline:
    def __init__(self, model: str, search_type: str = "hybrid", top_k: int = 10,
                 final_k: int = 5, reranker_model: str = RERANKER_MODEL,
                 use_rerank: bool = True, thinking: str | None = None,
                 prompt_variant: str = "default"):
        config.check_env()
        config.RERANKER_MODEL_NAME = reranker_model  # read by reranker.rerank()
        collection = config.collection_name(config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        store = load_vector_store(collection, search_type)
        if store._embeddings is not None:          # Jina dense query embedding (HTTP)
            store._embeddings = TimedQueryEmbedder(store._embeddings, "dense_ms")
        if store._sparse_embeddings is not None:   # BM25 query embedding (local)
            store._sparse_embeddings = TimedQueryEmbedder(store._sparse_embeddings, "sparse_ms")
        self.base = get_retriever(store, k=top_k)
        self.settings = {"model": model, "search_type": search_type, "top_k": top_k,
                         "final_k": final_k, "reranker_model": reranker_model,
                         "use_rerank": use_rerank, "prompt_variant": prompt_variant}
        self.model, self.final_k, self.use_rerank = model, final_k, use_rerank
        self.prompt_variant = prompt_variant
        self.llm = get_llm(model, thinking)

    # ---- spans ----
    @traceable(name="retrieve", run_type="retriever", process_inputs=_only("query"),
               process_outputs=_docs_out)
    def _retrieve(self, query: str, rec: dict) -> list:
        _timing.acc = {}
        t = time.perf_counter()
        docs = self.base.invoke(query)
        total = (time.perf_counter() - t) * 1000
        dense, sparse = _timing.acc.get("dense_ms", 0.0), _timing.acc.get("sparse_ms", 0.0)
        rec.update({"dense_embed_ms": dense, "sparse_embed_ms": sparse,
                    "qdrant_ms": max(total - dense - sparse, 0.0)})
        return docs

    @traceable(name="rerank", run_type="tool", process_inputs=_only("query"),
               process_outputs=_docs_out)
    def _rerank(self, query: str, candidates: list) -> list:
        if not self.use_rerank:
            return candidates[: self.final_k]
        return rerank(query, candidates, top_n=self.final_k)

    @traceable(name="generate", run_type="chain", process_inputs=_only("query"),
               process_outputs=lambda r: {"answer": r["answer"], "usage": r["usage"],
                                          "ttft_ms": r["ttft_ms"]})
    def _generate(self, query: str, context: list, t_start: float) -> dict:
        first, agg = None, None
        for chunk in self.llm.stream(build_messages(query, context, self.prompt_variant)):
            if first is None and chunk.text:
                first = time.perf_counter()
            agg = chunk if agg is None else agg + chunk
        answer = (agg.text if agg is not None else "") or ""
        usage = (agg.usage_metadata if agg is not None else None) or {}
        ttft_ms = (first - t_start) * 1000 if first else float("nan")
        run = get_current_run_tree()
        if run is not None:
            run.metadata.update({"ttft_ms": ttft_ms, "generator_model": self.model})
        return {"answer": answer, "usage": dict(usage), "ttft_ms": ttft_ms}

    def _retry(self, stage: str, fn, rec: dict):
        for attempt in range(1, STAGE_RETRIES + 1):
            try:
                return fn()
            except Exception as e:
                if attempt == STAGE_RETRIES:
                    rec["error"] = error_label(stage, e)
                    raise
                rec["retries"][stage] += 1
                time.sleep(2 * attempt)

    # ---- one request ----
    @traceable(name="rag_pipeline", run_type="chain", process_inputs=_only("query"),
               process_outputs=lambda r: {"answer": r.get("answer"), "error": r.get("error"),
                                          "sources": [c["source"] for c in r.get("context", [])]})
    def run(self, query: str, qid: str | None = None) -> dict:
        rec = {"id": qid, "query": query, "ok": False, "error": None,
               "retries": {"search": 0, "rerank": 0}, "context": []}
        root = get_current_run_tree()
        if root is not None:
            root.metadata.update({**self.settings, "question_id": qid})
            rec["run_id"] = str(root.id)
        t0 = time.perf_counter()
        try:
            cands = self._retry("search", lambda: self._retrieve(query, rec), rec)
            t1 = time.perf_counter()
            docs = self._retry("rerank", lambda: self._rerank(query, cands), rec)
            t2 = time.perf_counter()
            context = []
            for d in docs:
                chunk = {"source": d.metadata.get("source"), "text": d.page_content}
                for key in ("retrieval_rank", "rerank_score"):
                    if key in d.metadata:
                        chunk[key] = d.metadata[key]
                context.append(chunk)
            rec["context"] = context
            try:
                gen = self._generate(query, context, t0)
            except Exception as e:
                rec["error"] = error_label("generate", e)
                raise
            t3 = time.perf_counter()
        except Exception as e:
            rec["error"] = rec["error"] or error_label("pipeline", e)
            rec["e2e_ms"] = (time.perf_counter() - t0) * 1000
            return rec

        answer, usage = gen["answer"], gen["usage"]
        details = usage.get("input_token_details") or {}
        out_tokens = usage.get("output_tokens", 0)
        rec.update({
            "ok": bool(answer.strip()),
            "error": None if answer.strip() else "generate:empty_answer",
            "answer": answer,
            "declined": DECLINE_SENTENCE in answer,
            "search_ms": (t1 - t0) * 1000,
            "rerank_ms": (t2 - t1) * 1000,
            "generation_ms": (t3 - t2) * 1000,
            "ttft_ms": gen["ttft_ms"],
            "e2e_ms": (t3 - t0) * 1000,
            "input_tokens": usage.get("input_tokens", 0),
            "output_tokens": out_tokens,
            "cached_tokens": details.get("cache_read", 0) or 0,
            "reasoning_tokens": (usage.get("output_token_details") or {}).get("reasoning", 0) or 0,
            "ms_per_output_token": (t3 - t2) * 1000 / out_tokens if out_tokens else float("nan"),
            "answer_len": len(answer),
        })
        return rec
