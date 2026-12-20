"""Build an eval collection from the local data/ files.

  uv run python -m src_eval.ingest_local                          # c500 / o60
  uv run python -m src_eval.ingest_local --chunk-size 800 --chunk-overlap 100
  uv run python -m src_eval.ingest_local --force                  # delete and rebuild
  uv run python -m src_eval.ingest_local --dry-run                # no Jina/Qdrant calls

Collection name: hr_eval_c<size>_o<overlap>.
"""
import argparse
from collections import Counter

from src_eval import config
from src_eval.document_loader import load_local_documents
from src_eval.splitter import split_into_chunks


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data-dir", default=config.DATA_DIR)
    p.add_argument("--chunk-size", type=int, default=config.CHUNK_SIZE)
    p.add_argument("--chunk-overlap", type=int, default=config.CHUNK_OVERLAP)
    p.add_argument("--force", action="store_true", help="delete the collection first")
    p.add_argument("--dry-run", action="store_true", help="load and chunk only")
    args = p.parse_args()

    documents = load_local_documents(args.data_dir)
    if not documents:
        raise SystemExit(f"No .txt files found in '{args.data_dir}'.")
    chunks = split_into_chunks(documents, args.chunk_size, args.chunk_overlap)
    name = config.collection_name(args.chunk_size, args.chunk_overlap)

    print(f"{len(documents)} documents -> {len(chunks)} chunks -> {name}")
    for category, n in sorted(Counter(c.metadata["policy_category"] for c in chunks).items()):
        print(f"  {category:<20} {n}")
    if args.dry_run:
        print("Dry run: nothing sent to Jina or Qdrant.")
        return

    config.check_env()
    from src_eval.vector_store import build_vector_store, qdrant_client

    client = qdrant_client()
    if args.force and client.collection_exists(name):
        client.delete_collection(name)
        print(f"Deleted existing collection '{name}'.")

    build_vector_store(chunks, name)
    print(f"Done. '{name}' has {client.count(name).count} points.")


if __name__ == "__main__":
    main()
