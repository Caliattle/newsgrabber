"""Politics news scraper — BBC World, The Guardian World, NPR Politics."""

import logging
from typing import List, Dict, Any

from backend.scrapers.base import fetch_rss

logger = logging.getLogger(__name__)

SOURCES = [
    {
        "name": "BBC World",
        "url": "https://feeds.bbci.co.uk/news/world/rss.xml",
        "type": "rss",
    },
    {
        "name": "The Guardian World",
        "url": "https://www.theguardian.com/world/rss",
        "type": "rss",
    },
    {
        "name": "NPR Politics",
        "url": "https://feeds.npr.org/1014/rss.xml",
        "type": "rss",
    },
]


def scrape() -> List[Dict[str, Any]]:
    """Scrape politics articles from configured sources."""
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
