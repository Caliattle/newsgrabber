"""Science news scraper — NASA, Science Daily, Ars Technica Science."""

import logging
from typing import List, Dict, Any

from backend.scrapers.base import fetch_rss

logger = logging.getLogger(__name__)

SOURCES = [
    {
        "name": "NASA Breaking News",
        "url": "https://www.nasa.gov/rss/dyn/breaking_news.rss",
        "type": "rss",
    },
    {
        "name": "Science Daily",
        "url": "https://www.sciencedaily.com/rss/all.xml",
        "type": "rss",
    },
    {
        "name": "Ars Technica Science",
        "url": "https://feeds.arstechnica.com/arstechnica/science",
        "type": "rss",
    },
]


def scrape() -> List[Dict[str, Any]]:
    """Scrape science articles from configured sources."""
    all_articles = []
    for source in SOURCES:
        try:
            articles = fetch_rss(source["url"], source["name"])
            all_articles.extend(articles)
            logger.info(f"Fetched {len(articles)} articles from {source['name']}")
        except Exception as e:
            logger.error(f"Error scraping {source['name']}: {e}")
    return all_articles


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape()
    for a in results:
        print(f"[{a['source_name']}] {a['title']}: {a['url']}")
    print(f"\nTotal: {len(results)} articles")
