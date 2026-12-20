# Regression eval and online eval

Providers: generator Groq (`GROQ_API_KEY`), judge Gemini AI Studio (`GEMINI_API_KEY`),
tracing LangSmith (`LANGSMITH_API_KEY`). Jina and Qdrant as before. Full design: `plans/08-regression-and-online-eval.md`.

## One regression pass (no baseline needed)

```powershell
uv run python -m src_eval.offline_eval.regression.run_suite --limit 1     # smoke test, 3 questions
uv run python -m src_eval.offline_eval.regression.run_suite               # all 14, about 10 min
uv run python -m src_eval.offline_eval.regression.run_suite --only ops    # no judge calls
```

## Baseline (measure once, then keep)

`src_eval/offline_eval/regression/baseline.json` is provisional (theoretical numbers). Measure it:

```powershell
uv run python -m src_eval.offline_eval.regression.baseline --runs 3
```

It keeps the registry (direction, gate, floors) and replaces mean, std and noise. Replace a
measured baseline only with `--force`.

## Candidates (change something, compare)

```powershell
uv run python -m src_eval.offline_eval.regression.candidate --tag same-config
uv run python -m src_eval.offline_eval.regression.candidate --tag final-k-1 --final-k 1
uv run python -m src_eval.offline_eval.regression.candidate --tag no-rerank --no-rerank
uv run python -m src_eval.offline_eval.regression.candidate --tag small-model --model groq/openai/gpt-oss-20b
uv run python -m src_eval.offline_eval.regression.candidate --tag no-grounding --prompt-variant no-grounding
```

Results go to `regression/candidates.json`. Exit code 0 pass, 1 regression, 2 incomplete.

## Online eval (LangSmith project `hr-online`)

```powershell
uv run python -m src_eval.online_eval.replay --limit 4                    # make traces
uv run python -m src_eval.online_eval.score_traces --since 24h --sample 20
uv run python -m src_eval.online_eval.online_report --since 24h
```

Offline regression traces go to `hr-eval-offline`.
