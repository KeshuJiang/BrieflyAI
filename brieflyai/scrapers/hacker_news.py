import requests

HN_TOP_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{}.json"
AI_KEYWORDS = [
    "ai", "gpt", "llm", "openai", "anthropic", "gemini", "claude",
    "diffusion", "transformer", "machine learning", "deep learning",
    "neural", "generative", "stable diffusion", "midjourney", "hugging face",
    "fine-tuning", "rag", "vector", "embedding", "agent", "multimodal",
    "mistral", "llama", "copilot",
]


def scrape_hacker_news(max_items: int = 10) -> list[dict]:
    """Scrape top Hacker News stories related to AI/GenAI."""
    resp = requests.get(HN_TOP_URL, timeout=30)
    if resp.status_code != 200:
        return []

    story_ids = resp.json()[:200]
    results = []

    for sid in story_ids:
        item_resp = requests.get(HN_ITEM_URL.format(sid), timeout=10)
        if item_resp.status_code != 200:
            continue

        item = item_resp.json()
        if not item or item.get("type") != "story":
            continue

        title = item.get("title", "")
        title_lower = title.lower()

        if any(kw in title_lower for kw in AI_KEYWORDS):
            results.append({
                "source": "Hacker News",
                "title": title,
                "url": item.get("url", f"https://news.ycombinator.com/item?id={sid}"),
                "description": f"Score: {item.get('score', 0)} | Comments: {item.get('descendants', 0)}",
                "metadata": {
                    "score": item.get("score", 0),
                    "comments": item.get("descendants", 0),
                },
            })

        if len(results) >= max_items:
            break

    return results[:max_items]
