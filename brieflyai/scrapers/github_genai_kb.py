import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "BrieflyAI/1.0"}

# GitHub topic pages to search for GenAI/LLM knowledge-base projects
KB_TOPICS = [
    "rag",
    "retrieval-augmented-generation",
    "knowledge-base",
    "llm-applications",
    "langchain",
]

TOP_N = 5


def scrape_github_genai_kb(max_items: int = TOP_N) -> list[dict]:
    """Scrape top GenAI/LLM knowledge-base projects from GitHub topic pages."""
    seen = set()
    candidates: list[dict] = []

    for topic in KB_TOPICS:
        url = f"https://github.com/topics/{topic}?o=desc&s=stars"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
        except requests.RequestException:
            continue
        if resp.status_code != 200:
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        for article in soup.select("article.border"):
            link = article.select_one("h3 a:last-child")
            if not link:
                continue
            repo_path = link.get("href", "").strip("/")
            if not repo_path or repo_path in seen:
                continue
            seen.add(repo_path)

            desc_el = article.select_one("p.color-fg-muted")
            description = desc_el.get_text(strip=True) if desc_el else ""

            stars_el = article.select_one("a[href$='/stargazers']")
            stars = stars_el.get_text(strip=True) if stars_el else ""

            lang_el = article.select_one("[itemprop='programmingLanguage']")
            language = lang_el.get_text(strip=True) if lang_el else ""

            candidates.append({
                "source": "GitHub GenAI KB",
                "title": repo_path,
                "url": f"https://github.com/{repo_path}",
                "description": description,
                "metadata": {"language": language, "stars": stars, "topic": topic},
            })

        if len(candidates) >= max_items * 3:
            break

    # Return the first max_items — GitHub topic pages already sort by stars desc
    return candidates[:max_items]
