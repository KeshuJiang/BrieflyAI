import requests

HF_DAILY_PAPERS_API = "https://huggingface.co/api/daily_papers"
HEADERS = {"User-Agent": "BrieflyAI/1.0"}


def scrape_papers_with_code(max_items: int = 10) -> list[dict]:
    """Scrape trending papers from HuggingFace Daily Papers (formerly Papers With Code)."""
    resp = requests.get(HF_DAILY_PAPERS_API, headers=HEADERS, timeout=30)
    if resp.status_code != 200:
        return []

    papers = resp.json()
    results = []

    for item in papers[:max_items]:
        paper = item.get("paper", {})
        paper_id = paper.get("id", "")
        title = item.get("title") or paper.get("title", "")
        summary = item.get("summary") or paper.get("summary", "")
        url = f"https://huggingface.co/papers/{paper_id}" if paper_id else ""
        authors = ", ".join(a.get("name", "") for a in paper.get("authors", [])[:3])
        upvotes = paper.get("upvotes", 0)
        num_comments = item.get("numComments", 0)

        results.append({
            "source": "Papers With Code",
            "title": title,
            "url": url,
            "description": summary[:300],
            "metadata": {
                "authors": authors,
                "upvotes": upvotes,
                "comments": num_comments,
                "arxiv_id": paper_id,
            },
        })

    return results
