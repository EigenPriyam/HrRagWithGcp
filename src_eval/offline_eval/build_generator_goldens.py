"""Build the generator (faithfulness) dataset.

  uv run python -m src_eval.offline_eval.build_generator_goldens

Writes src_eval/goldens/faithfulness_dataset.json (everything) and
faithfulness_answerable.json (without the unanswerable questions) from
  retriever_goldens.json      questions the documents answer
  unanswerable_questions.json questions they do not answer

Each entry holds
  ideal_context       the chunks the generator should answer from
  distractor_context  what hybrid retrieval returns for the question, minus chunks
                      with the evidence (the "noisy" set; empty for unanswerable
                      questions)

Needs the Qdrant eval collection and JINA_API_KEY for the distractors. They are
saved in the file, so the evaluation itself does not retrieve anything.
"""
import json
import os
from collections import Counter

from src_eval import config
from src_eval.document_loader import load_local_documents
from src_eval.offline_eval.harness import GOLDEN_PATH, is_relevant, load_goldens
from src_eval.splitter import split_into_chunks
from src_eval.vector_store import get_retriever, load_vector_store

GOLDEN_DIR = os.path.join("src_eval", "goldens")
UNANSWERABLE_PATH = os.path.join(GOLDEN_DIR, "unanswerable_questions.json")
OUTPUT_PATH = os.path.join(GOLDEN_DIR, "faithfulness_dataset.json")
ANSWERABLE_PATH = os.path.join(GOLDEN_DIR, "faithfulness_answerable.json")
MAX_DISTRACTORS = 3
UNANSWERABLE_ANSWER = "The policy documents do not say."


def _record(item: dict, chunks: list, distractors: list, **fields) -> dict:
    return {
        "id": item["id"],
        "query": item["query"],
        **fields,
        "ideal_context": [c.page_content for c in chunks],
        "context_sources": [c.metadata["source"] for c in chunks],
        "distractor_context": [c.page_content for c in distractors],
        "distractor_sources": [c.metadata["source"] for c in distractors],
    }


def build() -> list[dict]:
    chunks = split_into_chunks(load_local_documents(config.DATA_DIR))
    config.check_env()
    store = load_vector_store(config.collection_name(config.CHUNK_SIZE, config.CHUNK_OVERLAP), "hybrid")
    retriever = get_retriever(store, k=config.RERANK_CANDIDATE_K)
    dataset = []

    for g in load_goldens(GOLDEN_PATH):
        golden = [c for c in chunks
                  if c.metadata["source"] in g["source_files"] and is_relevant(g, c.page_content)]
        for e in g["evidence"]:
            if not any(is_relevant({"evidence": [e]}, c.page_content) for c in golden):
                raise SystemExit(f"{g['id']}: no chunk holds the evidence: {e}")
        distractors = [d for d in retriever.invoke(g["query"])
                       if not is_relevant(g, d.page_content)][:MAX_DISTRACTORS]
        dataset.append(_record(g, golden, distractors,
                               question_type=g["question_type"], answerable=True,
                               ideal_answer=g["ideal_answer"]))

    with open(UNANSWERABLE_PATH, encoding="utf-8") as f:
        unanswerable = json.load(f)
    for u in unanswerable:
        context = []
        for source, anchor in u["context_anchors"]:
            match = next((c for c in chunks
                          if c.metadata["source"] == source and anchor in c.page_content), None)
            if match is None:
                raise SystemExit(f"{u['id']}: no chunk in {source} contains: {anchor}")
            if match not in context:
                context.append(match)
        dataset.append(_record(u, context, [],
                               question_type="unanswerable", answerable=False,
                               ideal_answer=UNANSWERABLE_ANSWER,
                               missing_fact=u["missing_fact"]))
    return dataset


def main() -> None:
    dataset = build()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)

    answerable = [d for d in dataset if d["answerable"]]
    with open(ANSWERABLE_PATH, "w", encoding="utf-8") as f:
        json.dump(answerable, f, indent=2, ensure_ascii=False)

    print(f"Wrote {len(dataset)} entries to {OUTPUT_PATH}")
    print(f"Wrote {len(answerable)} entries to {ANSWERABLE_PATH}")
    print("By type:", dict(Counter(d["question_type"] for d in dataset)))
    print("Golden chunks per question:",
          dict(sorted(Counter(len(d["ideal_context"]) for d in dataset).items())))


if __name__ == "__main__":
    main()
