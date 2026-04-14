from __future__ import annotations

import logging
import re

import httpx
from bs4 import BeautifulSoup

from ..config import settings


logger = logging.getLogger(__name__)


def clean_text(raw_html: str) -> str:
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def scrape_job_description(url: str) -> str:
    logger.info("scraping_job_description url=%s", url)
    with httpx.Client(timeout=settings.request_timeout_seconds, follow_redirects=True) as client:
        response = client.get(url, headers={"User-Agent": "Mozilla/5.0 JobAssistantAgent/1.0"})
        response.raise_for_status()
    text = clean_text(response.text)
    if len(text) < 100:
        raise ValueError("Scraped content is too short to be a usable job description.")
    return text

