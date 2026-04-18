from __future__ import annotations

import json
import statistics
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import settings
from app.services.analyzer import _call_openai_compatible, _heuristic_analysis
from app.services.prompts import build_resume_analysis_prompt
from app.services.resume_parser import parse_resume_text


@dataclass(slots=True)
class BenchmarkCase:
    case_id: str
    resume_text: str
    job_description_text: str
    expected_score: int
    expected_matched: set[str]
    expected_missing: set[str]


def _build_cases() -> list[BenchmarkCase]:
    return [
        BenchmarkCase(
            case_id="backend_python_1",
            resume_text="Python FastAPI SQL Docker APIs AWS CI/CD.",
            job_description_text="Need Python backend engineer with FastAPI SQL Docker APIs AWS.",
            expected_score=90,
            expected_matched={"python", "fastapi", "sql", "docker", "api", "aws"},
            expected_missing=set(),
        ),
        BenchmarkCase(
            case_id="data_ml_1",
            resume_text="Python pandas scikit-learn machine learning SQL.",
            job_description_text="Need Python machine learning engineer with PyTorch, SQL, AWS, Docker.",
            expected_score=55,
            expected_matched={"python", "machine learning", "sql"},
            expected_missing={"pytorch", "aws", "docker"},
        ),
        BenchmarkCase(
            case_id="fullstack_1",
            resume_text="TypeScript React Node.js REST API Docker PostgreSQL.",
            job_description_text="Looking for fullstack with React Node.js PostgreSQL Docker and AWS.",
            expected_score=72,
            expected_matched={"react", "node.js", "postgresql", "docker"},
            expected_missing={"aws"},
        ),
        BenchmarkCase(
            case_id="analytics_1",
            resume_text="Excel Tableau SQL dashboard analytics stakeholder communication.",
            job_description_text="Need BI analyst with SQL Tableau Power BI Python.",
            expected_score=60,
            expected_matched={"sql", "tableau"},
            expected_missing={"power bi", "python"},
        ),
        BenchmarkCase(
            case_id="cloud_backend_1",
            resume_text="Java Spring Boot microservices Kubernetes AWS Terraform.",
            job_description_text="Need backend engineer with Java Spring Boot AWS Terraform and Docker.",
            expected_score=80,
            expected_matched={"java", "spring", "aws", "terraform"},
            expected_missing={"docker"},
        ),
    ]


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 1.0
    return len(a & b) / len(union)


def _safe_set(values: list[str]) -> set[str]:
    return {v.strip().lower() for v in values if isinstance(v, str) and v.strip()}


def run_provider(provider: str, repeats: int) -> dict[str, Any]:
    original_provider = settings.llm_provider
    settings.llm_provider = provider
    cases = _build_cases()

    case_results: list[dict[str, Any]] = []
    failures = 0
    latencies: list[float] = []
    mae_parts: list[float] = []
    precision_parts: list[float] = []
    recall_parts: list[float] = []
    consistency_parts: list[float] = []

    for case in cases:
        attempt_scores: list[int] = []
        attempt_match_sets: list[set[str]] = []
        case_error: str | None = None

        for _ in range(repeats):
            start = time.perf_counter()
            try:
                if provider == "openai":
                    prompt = build_resume_analysis_prompt(
                        case.resume_text,
                        parse_resume_text(case.resume_text),
                        case.job_description_text,
                    )
                    model_output = _call_openai_compatible(prompt)
                    result_score = int(model_output["score"])
                    result_matched = [str(item) for item in model_output["matched_skills"]]
                    result_missing = [str(item) for item in model_output["missing_skills"]]
                else:
                    result = _heuristic_analysis(
                        resume_text=case.resume_text,
                        job_text=case.job_description_text,
                        source="provided_text",
                        scraped_url=None,
                    )
                    result_score = result.score
                    result_matched = result.matched_skills
                    result_missing = result.missing_skills

                elapsed_ms = (time.perf_counter() - start) * 1000
                latencies.append(elapsed_ms)
                attempt_scores.append(result_score)
                predicted_matched = _safe_set(result_matched)
                predicted_missing = _safe_set(result_missing)
                attempt_match_sets.append(predicted_matched)

                mae_parts.append(abs(result_score - case.expected_score))
                tp = len(predicted_matched & case.expected_matched)
                pred_total = len(predicted_matched)
                gold_total = len(case.expected_matched)
                precision_parts.append(tp / pred_total if pred_total else 1.0)
                recall_parts.append(tp / gold_total if gold_total else 1.0)
                _ = predicted_missing
            except Exception as exc:
                failures += 1
                case_error = str(exc)
                break

        if len(attempt_match_sets) >= 2:
            for idx in range(1, len(attempt_match_sets)):
                consistency_parts.append(_jaccard(attempt_match_sets[0], attempt_match_sets[idx]))

        case_results.append(
            {
                "case_id": case.case_id,
                "attempt_scores": attempt_scores,
                "score_mean": round(statistics.fmean(attempt_scores), 2) if attempt_scores else None,
                "score_stddev": round(statistics.pstdev(attempt_scores), 2) if len(attempt_scores) > 1 else 0.0,
                "error": case_error,
            }
        )

    settings.llm_provider = original_provider

    total_attempts = len(cases) * repeats
    success_attempts = total_attempts - failures
    summary = {
        "provider": provider,
        "repeats_per_case": repeats,
        "total_attempts": total_attempts,
        "success_attempts": success_attempts,
        "success_rate": round(success_attempts / total_attempts, 4) if total_attempts else 0.0,
        "avg_latency_ms": round(statistics.fmean(latencies), 2) if latencies else None,
        "score_mae": round(statistics.fmean(mae_parts), 2) if mae_parts else None,
        "matched_skill_precision": round(statistics.fmean(precision_parts), 4) if precision_parts else None,
        "matched_skill_recall": round(statistics.fmean(recall_parts), 4) if recall_parts else None,
        "matched_skill_consistency_jaccard": round(statistics.fmean(consistency_parts), 4) if consistency_parts else 1.0,
        "cases": case_results,
    }
    return summary


def write_outputs(output_dir: Path, results: list[dict[str, Any]]) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = output_dir / f"benchmark-{ts}.json"
    md_path = output_dir / f"benchmark-{ts}.md"

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "results": results,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = ["# Agent Benchmark Summary", "", f"Generated: {payload['generated_at_utc']}", ""]
    for result in results:
        lines.extend(
            [
                f"## Provider: {result['provider']}",
                f"- Success rate: {result['success_rate']}",
                f"- Avg latency ms: {result['avg_latency_ms']}",
                f"- Score MAE: {result['score_mae']}",
                f"- Matched skill precision: {result['matched_skill_precision']}",
                f"- Matched skill recall: {result['matched_skill_recall']}",
                f"- Matched skill consistency (Jaccard): {result['matched_skill_consistency_jaccard']}",
                "",
            ]
        )
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, md_path


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    providers = ["heuristic"]
    if settings.openai_api_key:
        providers.append("openai")

    repeats = 3
    results = [run_provider(provider, repeats) for provider in providers]
    json_path, md_path = write_outputs(project_root / "docs" / "benchmark-results", results)
    print(f"providers={providers}")
    print(f"json={json_path}")
    print(f"markdown={md_path}")


if __name__ == "__main__":
    main()
