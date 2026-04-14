from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.scraper import scrape_job_description


URLS = {
    "linkedin": "https://www.linkedin.com/jobs/view/software-engineer-applications-at-linkedin-4377889558",
    "indeed": "https://www.indeed.com/viewjob?jk=23aef200027db13e",
    "greenhouse": "https://job-boards.greenhouse.io/jobcorpsandbox/jobs/5829867002",
    "lever": "https://jobs.lever.co/spear-ai/a5fa5627-f9b5-40da-8226-32bffa0f5e37",
}


def main() -> None:
    for name, url in URLS.items():
        print(f"=== {name} ===")
        try:
            text = scrape_job_description(url)
            print(f"length={len(text)}")
            print(text[:500].encode("ascii", "ignore").decode())
            print()
        except Exception as exc:
            print(f"error={exc}")
            print()


if __name__ == "__main__":
    main()
