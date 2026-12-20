"""Golden loading, score summaries and result saving for the retriever eval."""
import json
import os
from collections import defaultdict
from datetime import datetime

GOLDEN_PATH = os.path.join("src_eval", "goldens", "retriever_goldens.json")
RESULTS_DIR = "results"
THRESHOLD = 0.7  # pass mark for the DeepEval metrics
JUDGE_METRICS = ("Contextual Recall", "Contextual Precision")


def load_goldens(path: str = GOLDEN_PATH) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _normalize(text: str) -> str:
    return " ".join(text.split()).lower()


def is_relevant(golden: dict, chunk: str) -> bool:
    text = _normalize(chunk)
    return any(_normalize(e) in text for e in golden["evidence"])


def chunk_records(golden: dict, docs: list) -> list[dict]:
    """What the retriever returned for one question, for manual review."""
    records = []
    for rank, d in enumerate(docs, 1):
        record = {
            "rank": rank,
            "source": d.metadata.get("source"),
            "contains_evidence": is_relevant(golden, d.page_content),
        }
        for key in ("retrieval_rank", "rerank_score"):
            if key in d.metadata:
                record[key] = d.metadata[key]
        record["text"] = d.page_content
        records.append(record)
    return records


def evidence_scores(golden: dict, chunks: list[str]) -> dict:
    """Judge-free metrics. A chunk is relevant if it contains any evidence string.
      hit_rate        1 if any retrieved chunk is relevant
      mrr             1 / rank of the first relevant chunk
      evidence_recall fraction of evidence strings found in the retrieved chunks
    """
    evidence = [_normalize(e) for e in golden["evidence"]]
    texts = [_normalize(c) for c in chunks]
    ranks = [i for i, t in enumerate(texts, 1) if any(e in t for e in evidence)]
    found = sum(any(e in t for t in texts) for e in evidence)
    return {
        "hit_rate": 1.0 if ranks else 0.0,
        "mrr": 1.0 / ranks[0] if ranks else 0.0,
        "evidence_recall": found / len(evidence),
    }


def summarize_by_metric(result, goldens: list[dict], local_scores: dict,
                        retrieved: dict) -> dict:
    """Average every metric overall and per question type.

    result       : deepeval EvaluationResult, or None when the judge was skipped
    local_scores : {golden id: evidence_scores(...)}
    retrieved    : {golden id: chunk_records(...)}
    """
    types = {g["id"]: g["question_type"] for g in goldens}
    scores = {gid: dict(s) for gid, s in local_scores.items()}
    reasons = defaultdict(dict)
    errors = []

    for test in (result.test_results if result else []):
        for m in test.metrics_data or []:
            if m.score is None:
                errors.append(f"{test.name} / {m.name}: {m.error}")
            else:
                scores[test.name][m.name] = m.score
                reasons[test.name][m.name] = m.reason

    buckets = defaultdict(lambda: defaultdict(list))
    for gid, metrics in scores.items():
        for name, value in metrics.items():
            buckets["overall"][name].append(value)
            buckets[types[gid]][name].append(value)

    return {
        "summary": {
            group: {name: round(sum(v) / len(v), 3) for name, v in metrics.items()}
            for group, metrics in buckets.items()
        },
        "per_question": {
            g["id"]: {
                "question_type": g["question_type"],
                "query": g["query"],
                "ideal_answer": g["ideal_answer"],
                "evidence": g["evidence"],
                "scores": scores[g["id"]],
                "judge_reasons": reasons.get(g["id"], {}),
                "retrieved": retrieved[g["id"]],
            }
            for g in goldens if g["id"] in scores
        },
        "errors": errors,
    }


def print_summary(title: str, report: dict) -> None:
    print(f"\n===== {title} =====")
    for group in ("overall", "conceptual", "identifier", "mixed", "unanswerable"):
        if group not in report["summary"]:
            continue
        print(f"\n{group}")
        for name, value in report["summary"][group].items():
            print(f"  {name:<24} {value:.3f}")
    if report["errors"]:
        print(f"\n{len(report['errors'])} metric(s) failed and are left out of the averages:")
        for e in report["errors"]:
            print(f"  {e}")


def save_report(report: dict, run_config: dict) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    name = "{}_{}_{}_top{}{}.json".format(
        datetime.now().strftime("%Y%m%d-%H%M%S"),
        run_config["collection"], run_config["search_type"],
        run_config["top_k"],
        f"_rerank{run_config['final_k']}_{run_config['reranker_model']}" if run_config["rerank"] == "yes" else "",
    )
    path = os.path.join(RESULTS_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"config": run_config, **report}, f, indent=2, ensure_ascii=False)
    write_markdown(report, run_config, path.removesuffix(".json") + ".md")
    return path


def _to_markdown(report: dict, run_config: dict) -> str:
    lines = ["# Retriever eval", ""]
    lines += [f"- **{k}**: {v}" for k, v in run_config.items()]

    groups = list(report["summary"])
    names = list(report["summary"].get("overall", {}))
    lines += ["", "## Summary", "", "| metric | " + " | ".join(groups) + " |",
              "|---" * (len(groups) + 1) + "|"]
    for name in names:
        values = [f"{report['summary'][g].get(name, float('nan')):.3f}" for g in groups]
        lines.append(f"| {name} | " + " | ".join(values) + " |")

    for gid, q in report["per_question"].items():
        lines += ["", "---", ""] + _question_block(gid, q)
    return "\n".join(lines) + "\n"


def _cell(text) -> str:
    """Keep a value on one line inside a Markdown table."""
    return " ".join(str(text).split()).replace("|", "\\|")


def _metric_rows(q: dict) -> list[tuple]:
    """(status, metric, score, threshold, reason) for one question."""
    scores, reasons = q["scores"], q["judge_reasons"]
    rows = []
    for name in JUDGE_METRICS:
        if name in scores:
            status = "✅ PASS" if scores[name] >= THRESHOLD else "❌ FAIL"
            rows.append((status, name, f"{scores[name]:.2f}", f"{THRESHOLD:.2f}",
                         reasons.get(name) or "-"))
        else:
            rows.append(("not run", name, "-", f"{THRESHOLD:.2f}",
                         "No judge score in this run."))

    chunks = q["retrieved"]
    ranks = [c["rank"] for c in chunks if c["contains_evidence"]]
    texts = [_normalize(c["text"]) for c in chunks]
    missing = [e for e in q["evidence"] if not any(_normalize(e) in t for t in texts)]
    total = len(q["evidence"])

    hit = (f"Evidence found at rank {', '.join(map(str, ranks))} of {len(chunks)}."
           if ranks else f"None of the {len(chunks)} chunks contains an evidence sentence.")
    mrr = (f"First chunk with evidence is at rank {ranks[0]}, so 1/{ranks[0]}."
           if ranks else "No chunk with evidence was retrieved.")
    recall = f"{total - len(missing)} of {total} evidence sentence(s) retrieved."
    if missing:
        recall += " Missing: " + " / ".join(f'"{e}"' for e in missing)

    for label, key, reason in (("Hit rate", "hit_rate", hit), ("MRR", "mrr", mrr),
                               ("Evidence recall", "evidence_recall", recall)):
        rows.append(("info", label, f"{scores[key]:.2f}", "-", reason))
    return rows


def _question_block(gid: str, q: dict) -> list[str]:
    """One question: header, a single metrics table, then the retrieved chunks."""
    judged = [q["scores"][n] for n in JUDGE_METRICS if n in q["scores"]]
    if any(s < THRESHOLD for s in judged):
        mark = "❌"
    elif len(judged) == len(JUDGE_METRICS):
        mark = "✅"
    else:
        mark = "➖"  # not (fully) judged

    lines = [f"## {mark} {gid} ({q['question_type']})", "",
             f"**Input:** {q['query']}", "",
             f"**Expected output:** {q['ideal_answer']}", "",
             "| Status | Metric | Score | Threshold | Reason |",
             "|---|---|---|---|---|"]
    lines += ["| " + " | ".join(_cell(v) for v in row) + " |" for row in _metric_rows(q)]

    lines += ["", "### Retrieved chunks"]
    for c in q["retrieved"]:
        found = "✅" if c["contains_evidence"] else "❌"
        extra = (f" (was #{c['retrieval_rank']}, rerank score {c['rerank_score']})"
                 if "rerank_score" in c else "")
        lines += ["", f"#### {found} {c['rank']}. {c['source']}{extra}", "",
                  "```text", c["text"], "```"]
    return lines


def write_markdown(report: dict, run_config: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as f:
        f.write(_to_markdown(report, run_config))
