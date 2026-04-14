"""Tests for briefing_generator."""
import json
from unittest.mock import MagicMock, patch

import pytest

from brieflyai.briefing_generator import generate_briefing, DAILY_PROMPT, WEEKLY_PROMPT


SAMPLE_DATA = {
    "github_trending": [{"source": "GitHub Trending", "title": "user/llm-tool", "url": "https://github.com/user/llm-tool", "description": "A toolkit", "metadata": {}}],
    "hacker_news": [{"source": "Hacker News", "title": "GPT-5 released", "url": "https://example.com", "description": "Score: 500", "metadata": {}}],
}

SAMPLE_CONFIG = {
    "bedrock": {
        "region": "us-east-1",
        "model_id": "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    }
}


def _mock_bedrock_response(text="This is the briefing."):
    body_mock = MagicMock()
    body_mock.read.return_value = json.dumps({
        "content": [{"text": text}]
    }).encode()
    return {"body": body_mock}


class TestGenerateBriefing:
    @patch("brieflyai.briefing_generator.boto3.client")
    def test_returns_briefing_text(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response("## Daily Briefing\nContent here.")
        mock_boto.return_value = client

        result = generate_briefing(SAMPLE_DATA, "daily", SAMPLE_CONFIG)
        assert result == "## Daily Briefing\nContent here."

    @patch("brieflyai.briefing_generator.boto3.client")
    def test_uses_daily_prompt_for_daily_mode(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response()
        mock_boto.return_value = client

        generate_briefing(SAMPLE_DATA, "daily", SAMPLE_CONFIG)

        call_kwargs = client.invoke_model.call_args
        body = json.loads(call_kwargs.kwargs.get("body") or call_kwargs.args[0] if call_kwargs.args else call_kwargs.kwargs["body"])
        prompt_text = body["messages"][0]["content"]
        assert "Daily GenAI Briefing" in prompt_text

    @patch("brieflyai.briefing_generator.boto3.client")
    def test_uses_weekly_prompt_for_weekly_mode(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response()
        mock_boto.return_value = client

        generate_briefing(SAMPLE_DATA, "weekly", SAMPLE_CONFIG)

        call_kwargs = client.invoke_model.call_args
        body = json.loads(call_kwargs.kwargs.get("body") or call_kwargs.args[0] if call_kwargs.args else call_kwargs.kwargs["body"])
        prompt_text = body["messages"][0]["content"]
        assert "Weekly GenAI Briefing" in prompt_text

    @patch("brieflyai.briefing_generator.boto3.client")
    def test_passes_scraped_data_in_prompt(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response()
        mock_boto.return_value = client

        generate_briefing(SAMPLE_DATA, "daily", SAMPLE_CONFIG)

        call_kwargs = client.invoke_model.call_args
        body = json.loads(call_kwargs.kwargs.get("body") or call_kwargs.args[0] if call_kwargs.args else call_kwargs.kwargs["body"])
        prompt_text = body["messages"][0]["content"]
        assert "GPT-5 released" in prompt_text
        assert "llm-tool" in prompt_text

    @patch("brieflyai.briefing_generator.boto3.client")
    def test_uses_model_id_from_config(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response()
        mock_boto.return_value = client

        config = {"bedrock": {"region": "us-west-2", "model_id": "custom-model-id"}}
        generate_briefing(SAMPLE_DATA, "daily", config)

        client.invoke_model.assert_called_once()
        call_kwargs = client.invoke_model.call_args
        assert call_kwargs.kwargs.get("modelId") == "custom-model-id"

    @patch("brieflyai.briefing_generator.boto3.client")
    def test_uses_region_from_config(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response()
        mock_boto.return_value = client

        config = {"bedrock": {"region": "eu-west-1", "model_id": "m"}}
        generate_briefing(SAMPLE_DATA, "daily", config)

        mock_boto.assert_called_once_with("bedrock-runtime", region_name="eu-west-1")

    @patch("brieflyai.briefing_generator.boto3.client")
    def test_uses_default_region_when_missing(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response()
        mock_boto.return_value = client

        generate_briefing(SAMPLE_DATA, "daily", {})
        mock_boto.assert_called_once_with("bedrock-runtime", region_name="us-east-1")

    @patch("brieflyai.briefing_generator.boto3.client")
    def test_max_tokens_set_to_4096(self, mock_boto):
        client = MagicMock()
        client.invoke_model.return_value = _mock_bedrock_response()
        mock_boto.return_value = client

        generate_briefing(SAMPLE_DATA, "daily", SAMPLE_CONFIG)

        call_kwargs = client.invoke_model.call_args
        body = json.loads(call_kwargs.kwargs.get("body") or call_kwargs.args[0] if call_kwargs.args else call_kwargs.kwargs["body"])
        assert body["max_tokens"] == 4096


class TestPromptTemplates:
    def test_daily_prompt_contains_date(self):
        prompt = DAILY_PROMPT.format(date="2026-04-13", data="{}")
        assert "2026-04-13" in prompt

    def test_weekly_prompt_contains_date(self):
        prompt = WEEKLY_PROMPT.format(date="2026-04-13", data="{}")
        assert "2026-04-13" in prompt

    def test_daily_prompt_sections(self):
        prompt = DAILY_PROMPT.format(date="2026-04-13", data="{}")
        for section in ["Popular Projects", "LLM Model Updates", "Trending Techniques", "AWS GenAI", "Key Takeaways"]:
            assert section in prompt

    def test_weekly_prompt_sections(self):
        prompt = WEEKLY_PROMPT.format(date="2026-04-13", data="{}")
        for section in ["Popular Projects", "LLM Model Updates", "Trending Techniques", "AWS GenAI", "Key Takeaways"]:
            assert section in prompt
