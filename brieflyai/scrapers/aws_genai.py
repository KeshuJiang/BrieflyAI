import feedparser

AWS_WHATS_NEW_FEED = "https://aws.amazon.com/about-aws/whats-new/recent/feed/"
AI_KEYWORDS = [
    "bedrock", "sagemaker", "generative ai", "foundation model",
    "titan", "anthropic", "claude", "llama", "mistral", "ai21",
    "machine learning", "deep learning", "transcribe", "comprehend",
    "rekognition", "textract", "polly", "lex", "kendra",
    "q developer", "amazon q", "codewhisperer", "partyrock",
    "trainium", "inferentia", "neuron",
]


def scrape_aws_genai(max_items: int = 10) -> list[dict]:
    """Scrape AWS What's New feed for GenAI-related service updates."""
    feed = feedparser.parse(AWS_WHATS_NEW_FEED)
    results = []

    for entry in feed.entries:
        title = entry.get("title", "")
        summary = entry.get("summary", "").replace("\n", " ").strip()
        title_lower = title.lower()
        summary_lower = summary.lower()

        if any(kw in title_lower or kw in summary_lower for kw in AI_KEYWORDS):
            results.append({
                "source": "AWS GenAI Updates",
                "title": title,
                "url": entry.get("link", ""),
                "description": summary[:300],
                "metadata": {
                    "published": entry.get("published", ""),
                },
            })

        if len(results) >= max_items:
            break

    return results[:max_items]
