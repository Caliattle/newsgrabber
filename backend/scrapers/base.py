"""Base scraper utilities shared across all topic scrapers."""

import datetime
import logging
from typing import List, Dict, Any, Optional

import feedparser
import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def fetch_rss(url: str, source_name: str, max_items: int = 10) -> List[Dict[str, Any]]:
    """Fetch and parse an RSS feed, returning a list of article dicts."""
    articles = []
    try:
        resp = requests.get(url, timeout=30, headers={"User-Agent": "newsgrabber/1.0"})
        resp.raise_for_status()
        feed = feedparser.parse(resp.text)
        for entry in feed.entries[:max_items]:
            content = ""
            if hasattr(entry, "summary"):
                content = entry.summary
            elif hasattr(entry, "description"):
                content = entry.description

            # Strip HTML tags from content
            if content:
                content = BeautifulSoup(content, "html.parser").get_text(separator=" ", strip=True)

            published_date = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    published_date = datetime.datetime(*entry.published_parsed[:6])
                except Exception:
                    pass

            articles.append(
                {
                    "url": entry.get("link", ""),
                    "title": entry.get("title", "Untitled"),
                    "raw_content": content or entry.get("title", ""),
                    "source_name": source_name,
                    "published_date": published_date,
                }
            )
    except Exception as e:
        logger.error(f"Error fetching RSS from {url}: {e}")
    return articles


def fetch_html_headlines(
    url: str,
    source_name: str,
    link_selector: str,
    base_url: str = "",
    max_items: int = 10,
) -> List[Dict[str, Any]]:
    """Scrape headlines from an HTML page using CSS selectors."""
    articles = []
    try:
        resp = requests.get(url, timeout=30, headers={"User-Agent": "newsgrabber/1.0"})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        links = soup.select(link_selector)[:max_items]
        for link in links:
            href = link.get("href", "")
            if href and not href.startswith("http"):
                href = base_url.rstrip("/") + "/" + href.lstrip("/")
            title = link.get_text(strip=True)
            if href and title:
                articles.append(
                    {
                        "url": href,
                        "title": title,
                        "raw_content": title,
                        "source_name": source_name,
                        "published_date": None,
                    }
                )
    except Exception as e:
        logger.error(f"Error fetching HTML from {url}: {e}")
    return articles
