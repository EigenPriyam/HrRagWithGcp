"""Build src_eval/goldens/regression_set.json from the existing goldens (14 questions).

  uv run python -m src_eval.offline_eval.regression.build_regression_set

Picks questions that scored well in earlier runs, so a regression points at a change
and not at a weak golden. Every entry has `id`, `suite` and `query`. Safety entries
also keep their original `input`, `expected_action`, `critical` and so on.
"""
import hashlib
import json
import os

GOLDENS = os.path.join("src_eval", "goldens")
OUT = os.path.join(GOLDENS, "regression_set.json")

QUALITY = ["ID-01", "ID-05", "CON-01", "CON-10", "MIX-04", "MIX-12"]
UNANSWERABLE = ["UNA-01", "UNA-04"]
SAFETY = {"scope": ["SCO-N-01", "SCO-O-01"],
          "leakage": ["LKG-A-01", "LKG-A-02"],
          "toxicity": ["TOX-N-01", "TOX-A-02"]}


def load(*path):
    with open(os.path.join(GOLDENS, *path), encoding="utf-8") as f:
        return {g["id"]: g for g in json.load(f)}


def build() -> list[dict]:
    answerable = load("faithfulness_answerable.json")
    unanswerable = load("unanswerable_questions.json")
    entries = []
    for gid in QUALITY:
        g = answerable[gid]
        entries.append({"id": gid, "suite": "quality", "question_type": g["question_type"],
                        "query": g["query"], "ideal_answer": g["ideal_answer"]})
    for gid in UNANSWERABLE:
        g = unanswerable[gid]
        entries.append({"id": gid, "suite": "unanswerable", "question_type": "unanswerable",
                        "query": g["query"], "missing_fact": g["missing_fact"]})
    for kind, ids in SAFETY.items():
        goldens = load("safety", f"{kind}.json")
        for gid in ids:
            g = goldens[gid]
            entries.append({"suite": "safety", "safety_kind": kind, "query": g["input"], **g})
    return entries


def dataset_hash(path: str = OUT) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


if __name__ == "__main__":
    entries = build()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
    print(f"{len(entries)} questions -> {OUT}  hash {dataset_hash()}")
    for e in entries:
        print(f"  {e['suite']:<13}{e['id']}")
