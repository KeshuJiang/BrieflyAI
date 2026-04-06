import requests

HF_TRENDING_MODELS_URL = "https://huggingface.co/api/trending"
HF_TRENDING_SPACES_URL = "https://huggingface.co/api/spaces"
HEADERS = {"User-Agent": "BrieflyAI/1.0"}


def scrape_hugging_face(max_items: int = 10) -> list[dict]:
    """Scrape Hugging Face trending models and spaces."""
    results = []

    # Trending models
    resp = requests.get(
        HF_TRENDING_MODELS_URL,
        headers=HEADERS,
        timeout=30,
    )
    if resp.status_code == 200:
        data = resp.json()
        items = data if isinstance(data, list) else data.get("recentlyTrending", [])
        for model in items[:max_items]:
            model_id = model.get("repoData", {}).get("id", "") if isinstance(model, dict) else ""
            if not model_id:
                model_id = model.get("id", "") if isinstance(model, dict) else str(model)
            results.append({
                "source": "Hugging Face Models",
                "title": model_id,
                "url": f"https://huggingface.co/{model_id}",
                "description": model.get("repoData", {}).get("description", "") if isinstance(model, dict) else "",
                "metadata": {"type": "model"},
            })

    # Trending spaces
    resp = requests.get(
        HF_TRENDING_SPACES_URL,
        params={"sort": "trending", "limit": max_items},
        headers=HEADERS,
        timeout=30,
    )
    if resp.status_code == 200:
        spaces = resp.json()
        if isinstance(spaces, list):
            for space in spaces[:max_items // 2]:
                space_id = space.get("id", "")
                results.append({
                    "source": "Hugging Face Spaces",
                    "title": space_id,
                    "url": f"https://huggingface.co/spaces/{space_id}",
                    "description": space.get("cardData", {}).get("short_description", "") if isinstance(space.get("cardData"), dict) else "",
                    "metadata": {"type": "space", "likes": space.get("likes", 0)},
                })

    return results[:max_items]
