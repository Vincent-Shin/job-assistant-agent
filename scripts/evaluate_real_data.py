from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sys

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import settings
from app.services.analyzer import analyze_resume_and_jd
from app.services.scraper import scrape_job_description


@dataclass(slots=True)
class JobData:
    url: str
    text: str


@dataclass(slots=True)
class ResumeData:
    name: str
    text: str


REAL_JOB_URLS = [
    "https://job-boards.greenhouse.io/eclipse/jobs/4981191008",
    "https://job-boards.greenhouse.io/ess/jobs/7645828003",
    "https://job-boards.greenhouse.io/aisquared/jobs/4604009006",
    "https://job-boards.greenhouse.io/jobcorpsandbox/jobs/5829867002",
    "https://job-boards.greenhouse.io/stripe/jobs/6581804",
    "https://jobs.lever.co/spear-ai/a5fa5627-f9b5-40da-8226-32bffa0f5e37",
    "https://jobs.lever.co/matchgroup/d50972ac-5f63-4062-bcb3-bd4466d9c594",
]


def extract_pdf_text(path: Path) -> str:
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages).strip()


def load_resumes(workspace_root: Path) -> list[ResumeData]:
    files = [
        workspace_root / "AI Engineering-Resume.pdf",
        workspace_root / "Backend-Resume (1).pdf",
        workspace_root / "DataScientist-Resume.pdf",
        workspace_root / "software engineering -Resume.pdf",
    ]
    resumes: list[ResumeData] = []
    for path in files:
        if not path.exists():
            continue
        text = extract_pdf_text(path)
        if text:
            resumes.append(ResumeData(name=path.name, text=text))
    return resumes


def load_jobs() -> tuple[list[JobData], list[str]]:
    jobs: list[JobData] = []
    errors: list[str] = []
    for url in REAL_JOB_URLS:
        try:
            text = scrape_job_description(url)
            jobs.append(JobData(url=url, text=text))
        except Exception as exc:
            errors.append(f"{url} -> {exc}")
    return jobs, errors


def evaluate(resumes: list[ResumeData], jobs: list[JobData]) -> dict[str, list[tuple[int, str, list[str]]]]:
    # Force deterministic and no-cost mode for bulk evaluation.
    settings.llm_provider = "heuristic"
    summary: dict[str, list[tuple[int, str, list[str]]]] = {}
    for resume in resumes:
        rows: list[tuple[int, str, list[str]]] = []
        for job in jobs:
            result = analyze_resume_and_jd(
                resume_text=resume.text,
                job_description_text=job.text,
            )
            rows.append((result.score, job.url, result.missing_skills[:5]))
        rows.sort(key=lambda x: x[0], reverse=True)
        summary[resume.name] = rows
    return summary


def write_report(
    output_path: Path,
    resumes: list[ResumeData],
    jobs: list[JobData],
    errors: list[str],
    summary: dict[str, list[tuple[int, str, list[str]]]],
    background_path: Path,
) -> None:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        "# Live Data Evaluation Report",
        "",
        f"Generated: {timestamp}",
        "",
        "## Inputs",
        f"- Resumes loaded: {len(resumes)}",
        f"- Job descriptions scraped live: {len(jobs)}",
        f"- Source list size: {len(REAL_JOB_URLS)}",
        f"- Background file present: {'yes' if background_path.exists() else 'no'}",
        "",
    ]

    if background_path.exists():
        background_excerpt = background_path.read_text(encoding="utf-8", errors="ignore").strip()
        excerpt = background_excerpt[:300].replace("\n", " ")
        lines += [
            "## Background Note",
            f"- File: `{background_path.name}`",
            f"- Excerpt: {excerpt}",
            "",
        ]

    if errors:
        lines += ["## Scrape Errors"]
        lines += [f"- {err}" for err in errors]
        lines += [""]

    lines += [
        "## Job URLs Used",
    ]
    lines += [f"- {job.url}" for job in jobs]
    lines += [""]

    lines += [
        "## Top Matches per Resume",
    ]
    for resume in resumes:
        lines.append(f"### {resume.name}")
        rows = summary.get(resume.name, [])[:3]
        if not rows:
            lines.append("- No results")
            lines.append("")
            continue
        for score, url, missing in rows:
            miss = ", ".join(missing) if missing else "none"
            lines.append(f"- Score `{score}` | {url}")
            lines.append(f"- Missing skills snapshot: {miss}")
        lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    workspace_root = project_root.parent
    report_path = project_root / "docs" / "live-data-eval.md"
    background_path = workspace_root / "Trung_Tuan_Mai_Master_Project_Background.md"

    resumes = load_resumes(workspace_root)
    jobs, errors = load_jobs()
    summary = evaluate(resumes, jobs)
    write_report(report_path, resumes, jobs, errors, summary, background_path)

    print(f"resumes={len(resumes)} jobs={len(jobs)} errors={len(errors)}")
    print(f"report={report_path}")


if __name__ == "__main__":
    main()
