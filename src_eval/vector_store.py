"""Qdrant store for retriever eval. Copy of src/vector_store.py with two changes:
  1. the BM25 sparse index uses Qdrant's IDF modifier;
  2. search type can be dense, sparse or hybrid.
One collection built here serves all three search types."""
import uuid
from functools import lru_cache

from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient, models

from src_eval import config
from src_eval.embeddings import get_embeddings_model

_ID_NAMESPACE = uuid.UUID("5b9c1a1e-8b1a-4f7d-9d5e-2b6a7c9d1e3f")

SEARCH_TYPES = {
    "dense": RetrievalMode.DENSE,
    "sparse": RetrievalMode.SPARSE,
    "hybrid": RetrievalMode.HYBRID,
}


@lru_cache(maxsize=1)
def qdrant_client() -> QdrantClient:
    return QdrantClient(url=config.QDRANT_URL, api_key=config.QDRANT_API_KEY)


def _sparse():
    return FastEmbedSparse(model_name=config.SPARSE_MODEL_NAME)


def _stable_chunk_id(chunk) -> str:
    key = f"{chunk.metadata.get('source', '')}::{chunk.page_content}"
    return str(uuid.uuid5(_ID_NAMESPACE, key))


def build_vector_store(chunks, collection_name: str) -> QdrantVectorStore:
    store = QdrantVectorStore.from_documents(
        documents=chunks,
        ids=[_stable_chunk_id(c) for c in chunks],
        embedding=get_embeddings_model(),
        sparse_embedding=_sparse(),
        sparse_vector_params={"modifier": models.Modifier.IDF},
        retrieval_mode=RetrievalMode.HYBRID,
        url=config.QDRANT_URL,
        api_key=config.QDRANT_API_KEY,
        collection_name=collection_name,
    )
    # Needed for metadata filtering on the category.
    store.client.create_payload_index(
        collection_name=collection_name,
        field_name="metadata.policy_category",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )
    return store


def load_vector_store(collection_name: str, search_type: str = "hybrid") -> QdrantVectorStore:
    if not qdrant_client().collection_exists(collection_name):
        raise SystemExit(
            f"Collection '{collection_name}' does not exist. Run "
            "`python -m src_eval.ingest_local` with the same chunk settings."
        )
    kwargs = dict(
        collection_name=collection_name,
        retrieval_mode=SEARCH_TYPES[search_type],
        url=config.QDRANT_URL,
        api_key=config.QDRANT_API_KEY,
    )
    if search_type in ("dense", "hybrid"):
        kwargs["embedding"] = get_embeddings_model()
    if search_type in ("sparse", "hybrid"):
        kwargs["sparse_embedding"] = _sparse()
    return QdrantVectorStore.from_existing_collection(**kwargs)


def get_retriever(vector_store, k: int = config.TOP_K, categories: list[str] | None = None):
    search_kwargs = {"k": k}
    if categories:
        search_kwargs["filter"] = models.Filter(must=[models.FieldCondition(
            key="metadata.policy_category",
            match=models.MatchAny(any=list(categories)),
        )])
    return vector_store.as_retriever(search_kwargs=search_kwargs)
