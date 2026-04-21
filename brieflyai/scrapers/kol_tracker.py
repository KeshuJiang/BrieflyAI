import logging
from collections.abc import Callable

import feedparser

logger = logging.getLogger(__name__)

HEADERS = {"User-Agent": "BrieflyAI/1.0 (GenAI briefing tool)"}


def _fetch_feed_rss(name: str, rss_url: str, source_prefix: str, item_type: str) -> list[dict]:
    """Fetch recent entries from an RSS/Atom feed (blog or YouTube)."""
    try:
        feed = feedparser.parse(rss_url)
        return [
            {
                "source": f"{source_prefix}/{name}",
                "title": entry.get("title", ""),
                "url": entry.get("link", ""),
                "description": entry.get("summary", "")[:300],
                "metadata": {
                    "author": name,
                    "published": entry.get("published", ""),
                    "type": item_type,
                },
            }
            for entry in feed.entries
        ]
    except Exception:
        logger.warning("Failed to fetch %s RSS for %s: %s", item_type, name, rss_url)
        return []


def make_kol_scraper(kols: list[dict]) -> Callable:
    """Factory: returns a scraper function bound to the given KOL list.

    Each KOL entry supports:
      name        (str, required) — display name
      blog_rss    (str, optional) — RSS/Atom feed URL
      youtube_rss (str, optional) — YouTube channel RSS URL
                                    (https://www.youtube.com/feeds/videos.xml?channel_id=...)
    """

    def scrape_kols(max_items: int = 10) -> list[dict]:
        """Scrape recent posts/videos from tracked KOLs."""
        if not kols:
            return []

        results = []
        per_kol = max(1, max_items // len(kols))

        for kol in kols:
            name = kol.get("name", "Unknown")
            blog_rss = kol.get("blog_rss")
            youtube_rss = kol.get("youtube_rss")

            kol_items: list[dict] = []
            if blog_rss:
                kol_items.extend(_fetch_feed_rss(name, blog_rss, "Blog", "blog_post"))
            if youtube_rss:
                kol_items.extend(_fetch_feed_rss(name, youtube_rss, "YouTube", "youtube_video"))

            results.extend(kol_items[:per_kol])

        return results[:max_items]

    return scrape_kols
