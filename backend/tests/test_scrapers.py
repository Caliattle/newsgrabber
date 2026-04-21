"""Test that scrapers have correct structure and handle errors gracefully."""

import pytest
from unittest.mock import patch, MagicMock

from backend.scrapers import tech, politics, business, sports, science


@pytest.mark.parametrize("scraper_mod", [tech, politics, business, science, sports])
def test_scraper_has_scrape_function(scraper_mod):
    """Each scraper module exposes a scrape() callable."""
    assert hasattr(scraper_mod, "scrape")
    assert callable(scraper_mod.scrape)


@pytest.mark.parametrize("scraper_mod", [tech, politics, business, science, sports])
def test_scraper_has_sources(scraper_mod):
    """Each scraper has at least 2 sources configured."""
    assert hasattr(scraper_mod, "SOURCES")
    assert len(scraper_mod.SOURCES) >= 2


@pytest.mark.parametrize("scraper_mod", [tech, politics, business, science, sports])
def test_scraper_returns_list(scraper_mod):
    """Scraper returns a list (may be empty if network unavailable)."""
    with patch("backend.scrapers.base.requests.get") as mock_get:
        # Simulate RSS response
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = """<?xml version="1.0"?>
        <rss version="2.0">
            <channel>
                <title>Test Feed</title>
                <item>
                    <title>Test Article</title>
                    <link>https://example.com/article1</link>
                    <description>Test description</description>
                </item>
                <item>
                    <title>Another Article</title>
                    <link>https://example.com/article2</link>
                    <description>Another description</description>
                </item>
            </channel>
        </rss>"""
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        result = scraper_mod.scrape()
        assert isinstance(result, list)
        if result:
            item = result[0]
            assert "url" in item
            assert "title" in item
            assert "raw_content" in item
            assert "source_name" in item
            assert "published_date" in item


@pytest.mark.parametrize("scraper_mod", [tech, politics, business, science, sports])
def test_scraper_handles_network_error(scraper_mod):
    """Scraper catches network errors gracefully."""
    with patch("backend.scrapers.base.requests.get") as mock_get:
        mock_get.side_effect = Exception("Network error")
        result = scraper_mod.scrape()
        # Should return empty list, not raise
        assert isinstance(result, list)
