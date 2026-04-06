import feedparser

ARXIV_FEED_URL = (
    "https://export.arxiv.org/api/query?"
    "search_query=cat:cs.AI+OR+cat:cs.CL+OR+cat:cs.LG&"
    "sortBy=submittedDate&sortOrder=descending&max_results={}"
)


def scrape_arxiv(max_items: int = 10) -> list[dict]:
    """Scrape recent AI papers from arXiv."""
    feed = feedparser.parse(ARXIV_FEED_URL.format(max_items * 2))
    results = []

    for entry in feed.entries:
        title = entry.get("title", "").replace("\n", " ").strip()
        summary = entry.get("summary", "").replace("\n", " ").strip()
        authors = ", ".join(a.get("name", "") for a in entry.get("authors", [])[:3])
        if len(entry.get("authors", [])) > 3:
            authors += " et al."

        categories = [t.get("term", "") for t in entry.get("tags", [])]

        results.append({
            "source": "arXiv",
            "title": title,
            "url": entry.get("link", ""),
            "description": summary[:300],
            "metadata": {
                "authors": authors,
                "categories": categories,
                "published": entry.get("published", ""),
            },
        })

    return results[:max_items]
