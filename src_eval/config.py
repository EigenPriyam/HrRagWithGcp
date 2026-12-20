"""Settings for the retriever-eval copy of the pipeline. src/ is not used."""
import os

from dotenv import load_dotenv

load_dotenv()

JINA_API_KEY = os.getenv("JINA_API_KEY")
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "jina-embeddings-v2-base-en")
SPARSE_MODEL_NAME = os.getenv("SPARSE_MODEL_NAME", "Qdrant/bm25")
RERANKER_MODEL_NAME = os.getenv("RERANKER_MODEL_NAME", "jina-reranker-v3.5")
RERANK_CANDIDATE_K = 12  # default top_k when reranking (shortlist size)

DATA_DIR = "data"
CHUNK_SIZE = 500
CHUNK_OVERLAP = 60
TOP_K = 5    # default top_k without reranking
FINAL_K = 5  # default number of chunks kept after reranking


def collection_name(chunk_size: int, chunk_overlap: int) -> str:
    """One collection per chunking setup, so experiments don't overwrite each
    other and the app's own collection is never touched."""
    return f"hr_eval_c{chunk_size}_o{chunk_overlap}"


def check_env() -> None:
    missing = [n for n, v in [
        ("JINA_API_KEY", JINA_API_KEY),
        ("QDRANT_URL", QDRANT_URL),
        ("QDRANT_API_KEY", QDRANT_API_KEY),
    ] if not v]
    if missing:
        raise SystemExit(f"Missing required .env values: {', '.join(missing)}")


def resolve_k(rerank: bool, top_k: int | None, final_k: int | None) -> tuple[int, int]:
    """top_k  = chunks fetched from Qdrant.
    final_k = chunks kept after reranking (only with --rerank).
    Without reranking the fetched chunks are the final ones."""
    if not rerank:
        if final_k is not None:
            raise SystemExit("--final-k only applies with --rerank. Use --top-k.")
        top_k = TOP_K if top_k is None else top_k
        return top_k, top_k
    top_k = RERANK_CANDIDATE_K if top_k is None else top_k
    final_k = FINAL_K if final_k is None else final_k
    if final_k > top_k:
        raise SystemExit(f"--final-k ({final_k}) cannot exceed --top-k ({top_k}).")
    return top_k, final_k
