import json
import logging
from datetime import date

import boto3

logger = logging.getLogger(__name__)

DAILY_PROMPT = """\
You are BrieflyAI, an expert GenAI analyst. Given the raw data below scraped from \
popular AI/ML sources today ({date}), produce a concise **Daily GenAI Briefing**.

Structure your briefing as follows:

## 🚀 Popular Projects
Highlight the top 10 hottest open-source projects and tools. For each:
- Project name with link
- What it does (1-2 sentences)
- Why it's trending (stars, community buzz, etc.)

## 🤖 Latest LLM Model Updates
Summarize the most recent LLM releases, updates, and benchmarks from frontier labs \
(OpenAI, Anthropic, Google, Meta, Mistral, etc.) and the open-source community. For each:
- Model name with link to announcement or model card, provider, and release date
- Key capabilities, context window, and notable improvements over prior versions
- How it compares to competing models and why practitioners should care

## 🔥 New Trending Techniques
Identify and summarize the most important new techniques, methods, or approaches \
that are gaining traction. For each, include:
- Name/title and a 2-3 sentence explanation
- Why it matters
- Link to source

## ☁️ AWS GenAI Service Updates
Summarize notable AWS GenAI service announcements (Bedrock, SageMaker, Amazon Q, etc.). For each:
- Service name with link to the AWS announcement, and what changed
- Why it matters for practitioners

## 💡 Key Takeaways
3-5 bullet points summarizing the most important things a GenAI practitioner should know today.

Keep it crisp, informative, and actionable. Use markdown formatting. \
Only include genuinely notable items — quality over quantity.

RAW DATA:
{data}
"""

WEEKLY_PROMPT = """\
You are BrieflyAI, an expert GenAI analyst. Given the aggregated raw data below \
from this week ({date}), produce a comprehensive **Weekly GenAI Briefing**.

Structure your briefing as follows:

## 🚀 Popular Projects & Tools
Highlight the top 10 hottest open-source projects, tools, and releases from this week. For each:
- Project name with link
- What it does and why it stood out
- Community traction metrics

## 🤖 Latest LLM Model Updates
Summarize LLM releases, updates, and significant benchmark results from this week across \
frontier labs (OpenAI, Anthropic, Google, Meta, Mistral, etc.) and the open-source community. For each:
- Model name with link to announcement or model card, provider, and release/announcement date
- Key capabilities, context window, pricing, and improvements over prior versions
- Competitive positioning and what it means for practitioners this week

## 🔥 Trending Techniques This Week
Identify the most significant new techniques, research breakthroughs, and methodological \
advances from this week. Group by theme. For each:
- Name/title and clear explanation
- Why it's significant
- Links to sources

## ☁️ AWS GenAI Service Updates
Summarize the week's AWS GenAI service announcements (Bedrock, SageMaker, Amazon Q, etc.). For each:
- Service name with link to the AWS announcement, and what changed
- Why it matters and how to take advantage of it

## 📊 Week in Numbers
Key stats: most starred repos, highest-voted papers, busiest discussions.

## 💡 Key Takeaways & What to Watch
5-7 bullet points on what matters most and emerging trends to track.

Be thorough but concise. Use markdown formatting. Focus on what's genuinely important.

RAW DATA:
{data}
"""


def generate_briefing(
    scraped_data: dict[str, list[dict]],
    mode: str,
    config: dict,
) -> str:
    """Use AWS Bedrock to generate a briefing from scraped data."""
    bedrock_config = config.get("bedrock", {})
    region = bedrock_config.get("region", "us-east-1")
    model_id = bedrock_config.get("model_id", "anthropic.claude-3-5-sonnet-20241022-v2:0")

    data_str = json.dumps(scraped_data, indent=2, default=str)
    today = date.today().isoformat()

    if mode == "weekly":
        prompt = WEEKLY_PROMPT.format(date=today, data=data_str)
    else:
        prompt = DAILY_PROMPT.format(date=today, data=data_str)

    client = boto3.client("bedrock-runtime", region_name=region)

    body = json.dumps({
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 4096,
        "messages": [{"role": "user", "content": prompt}],
    })

    logger.info("Calling Bedrock model %s...", model_id)
    response = client.invoke_model(
        modelId=model_id,
        contentType="application/json",
        accept="application/json",
        body=body,
    )

    result = json.loads(response["body"].read())
    return result["content"][0]["text"]
