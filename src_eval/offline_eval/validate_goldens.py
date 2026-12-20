"""Offline checks on the golden set (no network calls).

  uv run python -m src_eval.offline_eval.validate_goldens
  uv run python -m src_eval.offline_eval.validate_goldens --chunk-size 800 --chunk-overlap 100
"""
import argparse
import re
from collections import Counter

from src_eval import config
from src_eval.document_loader import load_local_documents
from src_eval.offline_eval.harness import GOLDEN_PATH, load_goldens
from src_eval.splitter import split_into_chunks

# FRM-LV-10, VPN-4031, POSH-5.3, OC-P ... plus short codes such as S3, T1, LTA.
CODE = re.compile(r"\b[A-Z]{1,5}-[A-Z0-9]+(?:[-.][A-Z0-9]+)*\b|\b[A-Z][0-9]\b|\b(?:BRK|WIL|LTA|STA|SL|IL)\b")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--goldens", default=GOLDEN_PATH)
    p.add_argument("--chunk-size", type=int, default=config.CHUNK_SIZE)
    p.add_argument("--chunk-overlap", type=int, default=config.CHUNK_OVERLAP)
    args = p.parse_args()

    goldens = load_goldens(args.goldens)
    documents = load_local_documents(config.DATA_DIR)
    text = {d.metadata["source"]: d.page_content for d in documents}
    chunks = split_into_chunks(documents, args.chunk_size, args.chunk_overlap)

    problems = []
    for field in ("id", "query"):
        for value, n in Counter(g[field] for g in goldens).items():
            if n > 1:
                problems.append(f"duplicate {field}: {value}")

    for g in goldens:
        gid = g["id"]
        missing = [f for f in g["source_files"] if f not in text]
        if missing:
            problems.append(f"{gid}: unknown source file(s) {missing}")
        for e in g["evidence"]:
            if not any(e in text.get(f, "") for f in g["source_files"]):
                problems.append(f"{gid}: evidence not in source file: {e}")
            elif not any(e in c.page_content for c in chunks):
                problems.append(f"{gid}: evidence is split across chunks: {e}")
        has_code = bool(CODE.search(g["query"]))
        if g["question_type"] == "conceptual" and has_code:
            problems.append(f"{gid}: conceptual question contains a code")
        if g["question_type"] in ("identifier", "mixed") and not has_code:
            problems.append(f"{gid}: {g['question_type']} question has no code")

    print(f"{len(goldens)} goldens: {dict(Counter(g['question_type'] for g in goldens))}")
    print(f"{len(chunks)} chunks at size={args.chunk_size}, overlap={args.chunk_overlap}")
    if problems:
        print(f"\n{len(problems)} problem(s):")
        for line in problems:
            print(f"  {line}")
        raise SystemExit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
