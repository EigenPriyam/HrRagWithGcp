"""Chunking. Copy of src/splitter.py with size and overlap as parameters."""
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src_eval import config


def split_into_chunks(documents, chunk_size: int = config.CHUNK_SIZE,
                      chunk_overlap: int = config.CHUNK_OVERLAP):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size, chunk_overlap=chunk_overlap,
    )
    return splitter.split_documents(documents)
