import json
import logging
from datetime import date

import boto3
from botocore.config import Config

logger = logging.getLogger(__name__)

# Each section defines which scraped sources it reads and what to produce.
# Key Takeaways is handled separately — it receives the assembled sections as input.

SECTIONS_DAILY = [
    {
        "key": "popular_projects",
        "heading": "## 🚀 Popular Projects",
        "sources": ["github_trending", "hacker_news"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Today is {date}.
Given the raw data below from GitHub Trending and Hacker News, write ONLY the \
"## 🚀 Popular Projects" section of a Daily GenAI Briefing.

Highlight the top 10 hottest open-source projects and tools. For each:
- Project name with link
- What it does (1-2 sentences)
- Why it's trending (stars, community buzz, etc.)

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "genai_kb",
        "heading": "## 📚 GenAI/LLM Knowledge Base",
        "sources": ["github_genai_kb"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Today is {date}.
Given the raw data below from GitHub topic pages (RAG, knowledge-base, LLM applications), \
write ONLY the "## 📚 GenAI/LLM Knowledge Base" section of a Daily GenAI Briefing.

Highlight the 5 most popular open-source GenAI/LLM knowledge-base and RAG projects. \
Use EXACTLY this format for each entry — no bullet lists, no deviations:

### [owner/repo](url)
One or two sentences describing what the project does.

**Why it's notable:** One sentence on star count, community adoption, or standout use case.

Only include genuinely notable items. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "llm_updates",
        "heading": "## 🤖 Latest LLM Model Updates",
        "sources": ["hugging_face", "hacker_news", "reddit"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Today is {date}.
Given the raw data below from Hugging Face, Hacker News, and Reddit, write ONLY the \
"## 🤖 Latest LLM Model Updates" section of a Daily GenAI Briefing.

Summarize the most recent LLM releases, updates, and benchmarks from frontier labs \
(OpenAI, Anthropic, Google, Meta, Mistral, etc.) and the open-source community. For each:
- Model name with link to announcement or model card, provider, and release date
- Key capabilities, context window, and notable improvements over prior versions
- How it compares to competing models and why practitioners should care

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "techniques",
        "heading": "## 🔥 New Trending Techniques",
        "sources": ["arxiv", "papers_with_code", "reddit"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Today is {date}.
Given the raw data below from arXiv, Papers With Code, and Reddit, write ONLY the \
"## 🔥 New Trending Techniques" section of a Daily GenAI Briefing.

Identify and summarize the most important new techniques, methods, or approaches \
that are gaining traction. For each:
- Name/title and a 2-3 sentence explanation
- Why it matters
- Link to source

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "aws_updates",
        "heading": "## ☁️ AWS GenAI Service Updates",
        "sources": ["aws_genai"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Today is {date}.
Given the raw data below from AWS GenAI news, write ONLY the \
"## ☁️ AWS GenAI Service Updates" section of a Daily GenAI Briefing.

Summarize notable AWS GenAI service announcements (Bedrock, SageMaker, Amazon Q, etc.). For each:
- Service name with link to the AWS announcement, and what changed
- Why it matters for practitioners

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "kol_highlights",
        "heading": "## 🎙️ KOL Highlights",
        "sources": ["kol_updates"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Today is {date}.
Given the raw data below from tracked influencers and thought leaders, write ONLY the \
"## 🎙️ KOL Highlights" section of a Daily GenAI Briefing.

Summarize the most noteworthy recent posts and videos. For each item:
- Author name and a link to the post/video
- 1-2 sentence summary of the key insight or announcement

If there is no data, output only: "## 🎙️ KOL Highlights\n_No updates today._"

Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
]

SECTIONS_WEEKLY = [
    {
        "key": "popular_projects",
        "heading": "## 🚀 Popular Projects & Tools",
        "sources": ["github_trending", "hacker_news"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the raw data below, write ONLY the "## 🚀 Popular Projects & Tools" section \
of a Weekly GenAI Briefing.

Highlight the top 10 hottest open-source projects, tools, and releases from this week. For each:
- Project name with link
- What it does and why it stood out
- Community traction metrics

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "genai_kb",
        "heading": "## 📚 GenAI/LLM Knowledge Base",
        "sources": ["github_genai_kb"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the raw data below from GitHub topic pages (RAG, knowledge-base, LLM applications), \
write ONLY the "## 📚 GenAI/LLM Knowledge Base" section of a Weekly GenAI Briefing.

Highlight the 5 most popular open-source GenAI/LLM knowledge-base and RAG projects. \
Use EXACTLY this format for each entry — no bullet lists, no deviations:

### [owner/repo](url)
One or two sentences describing what the project does.

**Why it's notable:** One sentence on star count, community adoption, or standout use case.

Only include genuinely notable items. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "llm_updates",
        "heading": "## 🤖 Latest LLM Model Updates",
        "sources": ["hugging_face", "hacker_news", "reddit"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the raw data below, write ONLY the "## 🤖 Latest LLM Model Updates" section \
of a Weekly GenAI Briefing.

Summarize LLM releases, updates, and significant benchmark results from this week. For each:
- Model name with link, provider, and release/announcement date
- Key capabilities, context window, pricing, and improvements over prior versions
- Competitive positioning and what it means for practitioners

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "techniques",
        "heading": "## 🔥 Trending Techniques This Week",
        "sources": ["arxiv", "papers_with_code"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the raw data below, write ONLY the "## 🔥 Trending Techniques This Week" section \
of a Weekly GenAI Briefing.

Identify the most significant new techniques, research breakthroughs, and methodological \
advances from this week. Group by theme. For each:
- Name/title and clear explanation
- Why it's significant
- Links to sources

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "aws_updates",
        "heading": "## ☁️ AWS GenAI Service Updates",
        "sources": ["aws_genai"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the raw data below, write ONLY the "## ☁️ AWS GenAI Service Updates" section \
of a Weekly GenAI Briefing.

Summarize the week's AWS GenAI service announcements (Bedrock, SageMaker, Amazon Q, etc.). For each:
- Service name with link, and what changed
- Why it matters and how to take advantage of it

Only include genuinely notable items. Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "kol_highlights",
        "heading": "## 🎙️ KOL Highlights",
        "sources": ["kol_updates"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the raw data below, write ONLY the "## 🎙️ KOL Highlights" section \
of a Weekly GenAI Briefing.

Summarize the most noteworthy posts and videos from tracked influencers published this week. For each:
- Author name and a link to the post/video
- 1-2 sentence summary of the key insight or announcement

If there is no data, output only: "## 🎙️ KOL Highlights\n_No updates this week._"

Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
    {
        "key": "week_in_numbers",
        "heading": "## 📊 Week in Numbers",
        "sources": ["github_trending", "papers_with_code", "reddit"],
        "prompt": """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the raw data below, write ONLY the "## 📊 Week in Numbers" section \
of a Weekly GenAI Briefing.

Highlight key stats: most starred repos, highest-voted papers, busiest discussions.

Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

RAW DATA:
{data}""",
    },
]

TAKEAWAYS_PROMPT_DAILY = """\
You are BrieflyAI, an expert GenAI analyst. Today is {date}.
Given the briefing sections below, write ONLY the "## 💡 Key Takeaways" section.

Provide 3-5 bullet points summarizing the most important things a GenAI practitioner \
should know today. Be crisp and actionable.

Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

BRIEFING SO FAR:
{sections}"""

TAKEAWAYS_PROMPT_WEEKLY = """\
You are BrieflyAI, an expert GenAI analyst. Week ending {date}.
Given the briefing sections below, write ONLY the "## 💡 Key Takeaways & What to Watch" section.

Provide 5-7 bullet points on what matters most and emerging trends to track. \
Be thorough but concise.

Use markdown. Do not use --- horizontal rules between items. Output the section heading and content only.

BRIEFING SO FAR:
{sections}"""


def _call_bedrock(client: "boto3.client", model_id: str, prompt: str) -> str:
    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}],
    })
    response = client.invoke_model_with_response_stream(
        modelId=model_id,
        contentType="application/json",
        accept="application/json",
        body=body,
    )
    chunks = []
    for event in response["body"]:
        chunk = json.loads(event["chunk"]["bytes"])
        if chunk.get("type") == "content_block_delta":
            delta = chunk.get("delta", {})
            if delta.get("type") == "text_delta":
                chunks.append(delta.get("text", ""))
    return "".join(chunks)


def generate_briefing(
    scraped_data: dict[str, list[dict]],
    mode: str,
    config: dict,
) -> str:
    """Generate a briefing by summarizing each section independently."""
    bedrock_config = config.get("bedrock", {})
    region = bedrock_config.get("region", "us-east-1")
    model_id = bedrock_config.get("model_id", "anthropic.claude-3-5-sonnet-20241022-v2:0")
    today = date.today().isoformat()

    client = boto3.client(
        "bedrock-runtime",
        region_name=region,
        config=Config(read_timeout=120, connect_timeout=10),
    )

    sections_def = SECTIONS_WEEKLY if mode == "weekly" else SECTIONS_DAILY
    takeaways_prompt = TAKEAWAYS_PROMPT_WEEKLY if mode == "weekly" else TAKEAWAYS_PROMPT_DAILY
    title = f"**Weekly GenAI Briefing — {today}**" if mode == "weekly" else f"**Daily GenAI Briefing — {today}**"

    generated_sections: list[str] = []

    for section in sections_def:
        section_data = {k: scraped_data[k] for k in section["sources"] if k in scraped_data}
        if not section_data and section["key"] != "kol_highlights":
            logger.warning("No data for section %s, skipping", section["key"])
            continue

        data_str = json.dumps(section_data, indent=2, default=str)
        prompt = section["prompt"].format(date=today, data=data_str)

        logger.info("Generating section: %s", section["heading"])
        text = _call_bedrock(client, model_id, prompt)
        generated_sections.append(text.strip())

    logger.info("Generating Key Takeaways...")
    takeaways = _call_bedrock(
        client,
        model_id,
        takeaways_prompt.format(date=today, sections="\n\n".join(generated_sections)),
    )
    generated_sections.append(takeaways.strip())

    return title + "\n\n" + "\n\n".join(generated_sections)
