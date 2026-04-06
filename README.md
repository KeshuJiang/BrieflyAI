# BrieflyAI

GenAI intelligence briefings delivered to your inbox. Scrapes top AI/ML sources, uses AWS Bedrock to synthesize insights, and emails you a polished daily or weekly briefing.

## Data Sources

| Source | What it captures |
|---|---|
| GitHub Trending | Hot AI/ML repos |
| Hacker News | Top AI-related stories |
| Hugging Face | Trending models & spaces |
| Reddit | r/MachineLearning, r/LocalLLaMA, r/StableDiffusion, r/artificial |
| arXiv | Latest AI/CL/ML papers |
| Papers With Code | Trending papers with implementations |

## Briefing Contents

- **Trending Techniques** — new methods, research breakthroughs, approaches gaining traction
- **Popular Projects** — hottest open-source repos, tools, and releases
- **Key Takeaways** — actionable summary for GenAI practitioners

## Setup

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure

Copy and edit the config:
```bash
cp .env.example .env
# Edit .env with your Gmail App Password
# Edit config.yaml with your email and preferences
```

**Gmail App Password**: Generate one at https://myaccount.google.com/apppasswords (requires 2FA enabled).

**AWS Credentials**: Ensure your AWS credentials are configured (`~/.aws/credentials`, env vars, or IAM role) with Bedrock access.

### 3. Edit `config.yaml`

Set your recipient email(s), sender email, AWS region, preferred Bedrock model, and toggle data sources on/off.

## Usage

```bash
# Daily briefing (dry run — prints to console, no email)
uv run brieflyai --mode daily --dry-run

# Daily briefing sent to email
uv run brieflyai --mode daily

# Weekly briefing
uv run brieflyai --mode weekly

# Save to file
uv run brieflyai --mode daily --output briefing.md

# Custom config path
uv run brieflyai --config /path/to/config.yaml
```

## Scheduling with OpenClaw

Configure OpenClaw to run:

- **Daily** (e.g., 8 AM): `uv run brieflyai --mode daily`
- **Weekly** (e.g., Monday 9 AM): `uv run brieflyai --mode weekly`

## Architecture

```
brieflyai/
├── main.py                 # CLI entrypoint (click)
├── config.py               # Config loader (YAML + env)
├── briefing_generator.py   # AWS Bedrock summarization
├── emailer.py              # Gmail SMTP sender + HTML template
├── templates/
│   └── email.html          # Jinja2 email template
└── scrapers/
    ├── github_trending.py
    ├── hacker_news.py
    ├── hugging_face.py
    ├── reddit.py
    ├── arxiv.py
    └── papers_with_code.py
```
