"""Jina cross-encoder reranking. Copy of src/reranker.py, plus RerankingRetriever."""
import requests

from src_eval import config

JINA_RERANK_URL = "https://api.jina.ai/v1/rerank"


def rerank(query: str, candidates: list, top_n: int = config.FINAL_K) -> list:
    """Re-score `candidates` against the query and return the best `top_n`."""
    if not candidates:
        return []
    response = requests.post(
        JINA_RERANK_URL,
        headers={"Authorization": f"Bearer {config.JINA_API_KEY}"},
        json={
            "model": config.RERANKER_MODEL_NAME,
            "query": query,
            "top_n": top_n,
            "documents": [c.page_content for c in candidates],
            "return_documents": False,
        },
        timeout=30,
    )
    response.raise_for_status()
    ranked = []
    for r in response.json()["results"]:
        doc = candidates[r["index"]]
        doc.metadata["retrieval_rank"] = r["index"] + 1
        doc.metadata["rerank_score"] = round(r["relevance_score"], 4)
        ranked.append(doc)
    return ranked


class RerankingRetriever:
    """Wraps a retriever that returns a wide shortlist and keeps the best final_k."""

    def __init__(self, base_retriever, final_k: int = config.FINAL_K):
        self.base_retriever = base_retriever
        self.final_k = final_k

    def invoke(self, query: str) -> list:
        return rerank(query, self.base_retriever.invoke(query), top_n=self.final_k)
