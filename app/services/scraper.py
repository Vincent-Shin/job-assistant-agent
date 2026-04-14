from __future__ import annotations

import json
import logging
import re
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from ..config import settings


logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36 JobAssistantAgent/1.0"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def clean_text(raw_html: str) -> str:
    soup = BeautifulSoup(raw_html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _clean_extracted_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _extract_from_json_ld(soup: BeautifulSoup) -> str | None:
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            raw = script.string or script.get_text()
            data = json.loads(raw)
        except Exception:
            continue
        candidates = data if isinstance(data, list) else [data]
        for candidate in candidates:
            if isinstance(candidate, dict):
                description = candidate.get("description")
                if isinstance(description, str) and len(description) > 120:
                    return clean_text(description)
    return None


def _extract_with_selectors(soup: BeautifulSoup, selectors: list[str]) -> str | None:
    for selector in selectors:
        node = soup.select_one(selector)
        if node:
            text = _clean_extracted_text(node.get_text(separator=" "))
            if len(text) > 120:
                return text
    return None


def _extract_linkedin(soup: BeautifulSoup) -> str | None:
    selectors = [
        ".show-more-less-html__markup",
        ".description__text",
        ".jobs-description__content",
        ".jobs-box__html-content",
    ]
    return _extract_with_selectors(soup, selectors) or _extract_from_json_ld(soup)


def _extract_indeed(soup: BeautifulSoup) -> str | None:
    selectors = [
        "#jobDescriptionText",
        '[data-testid="jobsearch-JobComponent-description"]',
        ".jobsearch-JobComponent-description",
    ]
    return _extract_with_selectors(soup, selectors) or _extract_from_json_ld(soup)


def _extract_greenhouse(soup: BeautifulSoup) -> str | None:
    selectors = [
        "#content",
        ".content",
        ".opening",
        ".opening-page",
        "main",
    ]
    return _extract_with_selectors(soup, selectors) or _extract_from_json_ld(soup)


def _extract_lever(soup: BeautifulSoup) -> str | None:
    selectors = [
        ".posting-page",
        ".posting",
        ".section-wrapper.page-full-width",
        "main",
    ]
    return _extract_with_selectors(soup, selectors) or _extract_from_json_ld(soup)


def _extract_generic(soup: BeautifulSoup) -> str | None:
    selectors = [
        "main",
        "article",
        '[role="main"]',
        ".job-description",
        ".description",
        ".content",
    ]
    return _extract_with_selectors(soup, selectors) or _extract_from_json_ld(soup)


def extract_job_description_from_html(url: str, raw_html: str) -> str:
    soup = BeautifulSoup(raw_html, "html.parser")
    hostname = urlparse(url).netloc.lower()
    extractors = []
    if "linkedin.com" in hostname:
        extractors = [_extract_linkedin, _extract_generic]
    elif "indeed.com" in hostname:
        extractors = [_extract_indeed, _extract_generic]
    elif "greenhouse.io" in hostname:
        extractors = [_extract_greenhouse, _extract_generic]
    elif "lever.co" in hostname:
        extractors = [_extract_lever, _extract_generic]
    else:
        extractors = [_extract_generic]

    for extractor in extractors:
        text = extractor(soup)
        if text and len(text) > 120:
            return text

    fallback = clean_text(raw_html)
    if len(fallback) > 120:
        return fallback
    raise ValueError("Unable to extract a usable job description from the page.")


def scrape_job_description(url: str) -> str:
    logger.info("scraping_job_description url=%s", url)
    hostname = urlparse(url).netloc.lower()
    with httpx.Client(timeout=settings.request_timeout_seconds, follow_redirects=True) as client:
        response = client.get(url, headers=DEFAULT_HEADERS)

    if response.status_code in {401, 403}:
        if "indeed.com" in hostname:
            raise ValueError(
                "Indeed blocked automated access with a security check. "
                "Paste the job description text manually or use a browser-authenticated capture."
            )
        raise ValueError(
            "The target site blocked automated access. "
            "Paste the job description text manually or use a browser session export."
        )

    response.raise_for_status()
    text = extract_job_description_from_html(url, response.text)
    if len(text) < 100:
        raise ValueError("Scraped content is too short to be a usable job description.")
    return text
