"""Business news scraper — MarketWatch, CNBC, Bloomberg."""

import logging
from typing import List, Dict, Any

from backend.scrapers.base import fetch_rss

logger = logging.getLogger(__name__)

SOURCES = [
    {
        "name": "MarketWatch Top Stories",
        "url": "https://feeds.content.dowjones.io/public/rss/mw_topstories",
        "type": "rss",
    },
    {
        "name": "CNBC Top News",
        "url": "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114",
        "type": "rss",
    },
    {
        "name": "Bloomberg",
        "url": "https://feeds.bloomberg.com/markets/news.rss",
        "type": "rss",
    },
]


def scrape() -> List[Dict[str, Any]]:
    """Scrape business articles from configured sources."""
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
