"""Tests for emailer."""
import smtplib
from unittest.mock import MagicMock, patch, call

import pytest

from brieflyai.emailer import send_briefing, _markdown_to_html


SAMPLE_CONFIG = {
    "email": {
        "recipients": ["user@example.com"],
        "sender_email": "sender@gmail.com",
        "password": "test-password",
        "smtp_host": "smtp.gmail.com",
        "smtp_port": 587,
    }
}


class TestMarkdownToHtml:
    def test_h2_heading(self):
        html = _markdown_to_html("## Hello World")
        assert "<h2>Hello World</h2>" in html

    def test_h3_heading(self):
        html = _markdown_to_html("### Sub heading")
        assert "<h3>Sub heading</h3>" in html

    def test_unordered_list(self):
        html = _markdown_to_html("- Item one\n- Item two")
        assert "<ul>" in html
        assert "<li>Item one</li>" in html
        assert "<li>Item two</li>" in html
        assert "</ul>" in html

    def test_bold_text(self):
        html = _markdown_to_html("**bold text** here")
        assert "<strong>bold text</strong>" in html

    def test_link_conversion(self):
        html = _markdown_to_html("[Click here](https://example.com)")
        assert '<a href="https://example.com">Click here</a>' in html

    def test_paragraph(self):
        html = _markdown_to_html("Plain paragraph text.")
        assert "<p>Plain paragraph text.</p>" in html

    def test_list_closes_before_heading(self):
        md = "- item\n## New Section"
        html = _markdown_to_html(md)
        ul_end = html.index("</ul>")
        h2_start = html.index("<h2>")
        assert ul_end < h2_start

    def test_link_in_list_item(self):
        html = _markdown_to_html("- [Link](https://example.com)")
        assert '<a href="https://example.com">Link</a>' in html

    def test_bold_in_heading_stripped(self):
        html = _markdown_to_html("## **Bold Heading**")
        assert "<strong>" not in html
        assert "Bold Heading" in html

    def test_empty_lines_ignored(self):
        html = _markdown_to_html("Line one\n\nLine two")
        assert "<p>Line one</p>" in html
        assert "<p>Line two</p>" in html


class TestSendBriefing:
    @patch("brieflyai.emailer.smtplib.SMTP")
    def test_sends_to_all_recipients(self, mock_smtp_class):
        config = {
            "email": {
                "recipients": ["a@example.com", "b@example.com"],
                "sender_email": "sender@gmail.com",
                "password": "pw",
                "smtp_host": "smtp.gmail.com",
                "smtp_port": 587,
            }
        }
        smtp_instance = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=smtp_instance)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        send_briefing("# Briefing", "daily", config)
        assert smtp_instance.send_message.call_count == 2

    @patch("brieflyai.emailer.smtplib.SMTP")
    def test_raises_without_password(self, mock_smtp_class):
        config = {
            "email": {
                "recipients": ["user@example.com"],
                "sender_email": "sender@gmail.com",
                "password": "",
            }
        }
        with pytest.raises(ValueError, match="GMAIL_APP_PASSWORD"):
            send_briefing("content", "daily", config)

    @patch("brieflyai.emailer.smtplib.SMTP")
    def test_subject_contains_daily_label(self, mock_smtp_class):
        smtp_instance = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=smtp_instance)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        send_briefing("content", "daily", SAMPLE_CONFIG)

        msg = smtp_instance.send_message.call_args[0][0]
        assert "Daily" in msg["Subject"]

    @patch("brieflyai.emailer.smtplib.SMTP")
    def test_subject_contains_weekly_label(self, mock_smtp_class):
        smtp_instance = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=smtp_instance)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        send_briefing("content", "weekly", SAMPLE_CONFIG)

        msg = smtp_instance.send_message.call_args[0][0]
        assert "Weekly" in msg["Subject"]

    @patch("brieflyai.emailer.smtplib.SMTP")
    def test_uses_starttls_and_login(self, mock_smtp_class):
        smtp_instance = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=smtp_instance)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        send_briefing("content", "daily", SAMPLE_CONFIG)

        smtp_instance.starttls.assert_called_once()
        smtp_instance.login.assert_called_once_with("sender@gmail.com", "test-password")

    @patch("brieflyai.emailer.smtplib.SMTP")
    def test_smtp_host_and_port(self, mock_smtp_class):
        smtp_instance = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=smtp_instance)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        config = {**SAMPLE_CONFIG, "email": {**SAMPLE_CONFIG["email"], "smtp_host": "smtp.custom.com", "smtp_port": 465}}
        send_briefing("content", "daily", config)

        mock_smtp_class.assert_called_with("smtp.custom.com", 465)

    @patch("brieflyai.emailer.smtplib.SMTP")
    def test_message_has_html_and_plain_parts(self, mock_smtp_class):
        smtp_instance = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=smtp_instance)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        send_briefing("## Hello", "daily", SAMPLE_CONFIG)

        msg = smtp_instance.send_message.call_args[0][0]
        content_types = [part.get_content_type() for part in msg.walk()]
        assert "text/plain" in content_types
        assert "text/html" in content_types
