# Model Quality Monitoring (Provider + Quota Aware)

This document defines a lightweight process to monitor model quality across providers for the 3-week MVP.

## Goals
- Compare reliability between `heuristic` and `openai` modes.
- Track structured output quality for resume scoring.
- Track latency and failure behavior when quota/rate limits are hit.

## What We Measure
- `success_rate`: successful responses / total attempts.
- `avg_latency_ms`: average response latency.
- `score_mae`: mean absolute error vs benchmark expected score.
- `matched_skill_precision`: skill overlap precision.
- `matched_skill_recall`: skill overlap recall.
- `matched_skill_consistency_jaccard`: stability across repeated runs.

## How To Run
```powershell
.\.venv\Scripts\python scripts/run_agent_benchmark.py
```

Outputs are saved under:
- `docs/benchmark-results/*.json`
- `docs/benchmark-results/*.md`

## Provider Notes
- `heuristic` mode is deterministic and zero-cost.
- `openai` mode uses the configured OpenAI-compatible provider (`OPENAI_BASE_URL` and `OPENAI_MODEL`).
- If provider quota/rate limit is hit, benchmark captures failures and lowers `success_rate`.

## Recommended Demo Policy
- Keep `heuristic` as guaranteed fallback during demos.
- Run benchmark once in `openai` mode before final submission to show model-backed results.
- Record provider settings used in the demo video for reproducibility.
