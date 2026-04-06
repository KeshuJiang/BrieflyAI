import requests
from bs4 import BeautifulSoup

GITHUB_TRENDING_URL = "https://github.com/trending"
AI_TOPICS = [
    "machine-learning", "deep-learning", "artificial-intelligence",
    "llm", "generative-ai", "transformer", "diffusion",
]
HEADERS = {"User-Agent": "BrieflyAI/1.0"}


def scrape_github_trending(max_items: int = 10) -> list[dict]:
    """Scrape GitHub trending repositories filtered for AI/GenAI topics."""
    results = []

    for topic in ["", "?since=daily&spoken_language_code=en"]:
        url = GITHUB_TRENDING_URL + topic
        resp = requests.get(url, headers=HEADERS, timeout=30)
        if resp.status_code != 200:
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        for article in soup.select("article.Box-row"):
            repo_link = article.select_one("h2 a")
            if not repo_link:
                continue

            repo_name = repo_link.get("href", "").strip("/")
            description_el = article.select_one("p")
            description = description_el.get_text(strip=True) if description_el else ""
            lang_el = article.select_one("[itemprop='programmingLanguage']")
            language = lang_el.get_text(strip=True) if lang_el else ""
            stars_el = article.select("a.Link--muted")
            stars = stars_el[0].get_text(strip=True) if stars_el else ""

            desc_lower = description.lower()
            name_lower = repo_name.lower()
            is_ai = any(
                kw in desc_lower or kw in name_lower
                for kw in AI_TOPICS
            ) or language.lower() in ("python", "jupyter notebook")

            if is_ai:
                results.append({
                    "source": "GitHub Trending",
                    "title": repo_name,
                    "url": f"https://github.com/{repo_name}",
                    "description": description,
                    "metadata": {"language": language, "stars": stars},
                })

        if len(results) >= max_items:
            break

    return results[:max_items]
