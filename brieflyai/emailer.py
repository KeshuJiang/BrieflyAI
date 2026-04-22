import logging
import re
import smtplib
from datetime import date
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from jinja2 import Template

logger = logging.getLogger(__name__)

TEMPLATE_PATH = Path(__file__).parent / "templates" / "email.html"


def _markdown_to_html(md: str) -> str:
    """Minimal markdown to HTML conversion for email content."""
    lines = md.split("\n")
    html_lines = []
    in_list = False

    for line in lines:
        stripped = line.strip()

        if stripped.startswith("## "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            heading = re.sub(r'\*\*(.+?)\*\*', r'\1', stripped[3:])
            heading = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', heading)
            html_lines.append(f"<h2>{heading}</h2>")
        elif stripped.startswith("### "):
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            heading = re.sub(r'\*\*(.+?)\*\*', r'\1', stripped[4:])
            heading = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', heading)
            html_lines.append(f"<h3>{heading}</h3>")
        elif stripped.startswith("- ") or stripped.startswith("* "):
            if not in_list:
                html_lines.append("<ul>")
                in_list = True
            content = stripped[2:]
            content = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', content)
            content = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', content)
            html_lines.append(f"<li>{content}</li>")
        elif stripped == "":
            if in_list:
                html_lines.append("</ul>")
                in_list = False
        else:
            if in_list:
                html_lines.append("</ul>")
                in_list = False
            content = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', stripped)
            content = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', content)
            html_lines.append(f"<p>{content}</p>")

    if in_list:
        html_lines.append("</ul>")

    return "\n".join(html_lines)


def render_email(briefing_md: str, mode: str) -> tuple[str, str, str]:
    """Render briefing markdown into email components.

    Returns (subject, html_content, today_iso).
    """
    today = date.today().isoformat()
    mode_label = "Daily" if mode == "daily" else "Weekly"
    subject = f"BrieflyAI {mode_label} GenAI Briefing - {today}"
    template = Template(TEMPLATE_PATH.read_text())
    html_content = template.render(
        title=f"{mode_label} GenAI Briefing",
        subtitle=f"Your {mode_label.lower()} digest of AI trends, techniques & projects",
        content=_markdown_to_html(briefing_md),
        date=today,
    )
    return subject, html_content, today


def send_briefing(briefing_md: str, mode: str, config: dict) -> None:
    """Send the briefing via Gmail SMTP."""
    email_config = config["email"]
    recipients = email_config["recipients"]
    sender = email_config["sender_email"]
    password = email_config.get("password", "")
    smtp_host = email_config.get("smtp_host", "smtp.gmail.com")
    smtp_port = email_config.get("smtp_port", 587)

    if not password:
        raise ValueError("GMAIL_APP_PASSWORD not set. See .env.example")

    subject, html_content, today = render_email(briefing_md, mode)

    for recipient in recipients:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = recipient

        msg.attach(MIMEText(briefing_md, "plain"))
        msg.attach(MIMEText(html_content, "html"))

        attachment = MIMEBase("text", "markdown")
        attachment.set_payload(briefing_md.encode("utf-8"))
        attachment.add_header("Content-Disposition", "attachment", filename=f"brieflyai-{mode}-{today}.md")
        msg.attach(attachment)

        logger.info("Sending briefing to %s...", recipient)
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(sender, password)
            server.send_message(msg)

        logger.info("Sent successfully to %s", recipient)
