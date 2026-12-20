"""Read local .txt files into Documents. Local-disk version of
src/document_loader.py (same metadata keys, no GCS)."""
import glob
import os

from langchain_core.documents import Document


def extract_policy_category(text: str) -> str:
    """'Policy Category: X' (HR files) or 'Category: X' (other files),
    looked for in the first 5 lines."""
    for line in text.splitlines()[:5]:
        if line.strip().lower().startswith(("policy category:", "category:")):
            return line.split(":", 1)[1].strip()
    return "Unknown"


def load_local_documents(data_dir: str) -> list[Document]:
    documents = []
    for path in sorted(glob.glob(os.path.join(data_dir, "*.txt"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        documents.append(Document(
            page_content=text,
            metadata={
                "source": os.path.basename(path),
                "policy_category": extract_policy_category(text),
            },
        ))
    return documents
