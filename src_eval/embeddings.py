"""Dense embeddings (Jina). Copy of src/embeddings.py."""
from langchain_community.embeddings import JinaEmbeddings

from src_eval import config


def get_embeddings_model():
    return JinaEmbeddings(
        jina_api_key=config.JINA_API_KEY,
        model_name=config.EMBEDDING_MODEL_NAME,
    )
