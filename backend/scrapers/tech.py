"""Tech news scraper — Hacker News, The Verge."""

import logging
from typing import List, Dict, Any

from backend.scrapers.base import fetch_rss

logger = logging.getLogger(__name__)

SOURCES = [
    {
        "name": "Hacker News",
        "url": "https://hnrss.org/frontpage",
        "type": "rss",
    },
    {
        "name": "The Verge",
        "url": "https://www.theverge.com/rss/index.xml",
        "type": "rss",
    },
    {
        "name": "Ars Technica",
        "url": "https://feeds.arstechnica.com/arstechnica/technology-lab",
        "type": "rss",
    },
]


def scrape() -> List[Dict[str, Any]]:
    """Scrape tech articles from configured sources."""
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
