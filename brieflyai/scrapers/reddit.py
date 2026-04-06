import requests

SUBREDDITS = ["MachineLearning", "artificial", "LocalLLaMA", "StableDiffusion"]
REDDIT_URL = "https://www.reddit.com/r/{}/hot.json?limit=25"
HEADERS = {"User-Agent": "BrieflyAI/1.0 (GenAI briefing tool)"}


def scrape_reddit(max_items: int = 10) -> list[dict]:
    """Scrape hot posts from AI-related subreddits."""
    results = []

    for sub in SUBREDDITS:
        resp = requests.get(
            REDDIT_URL.format(sub),
            headers=HEADERS,
            timeout=30,
        )
        if resp.status_code != 200:
            continue

        data = resp.json()
        posts = data.get("data", {}).get("children", [])

        for post in posts:
            p = post.get("data", {})
            if p.get("stickied"):
                continue

            results.append({
                "source": f"Reddit r/{sub}",
                "title": p.get("title", ""),
                "url": f"https://reddit.com{p.get('permalink', '')}",
                "description": (p.get("selftext", "")[:200] or p.get("url", "")),
                "metadata": {
                    "score": p.get("score", 0),
                    "comments": p.get("num_comments", 0),
                    "subreddit": sub,
                },
            })

    results.sort(key=lambda x: x["metadata"].get("score", 0), reverse=True)
    return results[:max_items]
