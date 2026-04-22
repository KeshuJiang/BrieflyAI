from .github_trending import scrape_github_trending
from .hacker_news import scrape_hacker_news
from .hugging_face import scrape_hugging_face
from .reddit import scrape_reddit
from .arxiv import scrape_arxiv
from .papers_with_code import scrape_papers_with_code
from .aws_genai import scrape_aws_genai
from .kol_tracker import make_kol_scraper
from .github_genai_kb import scrape_github_genai_kb

ALL_SCRAPERS = {
    "github_trending": scrape_github_trending,
    "hacker_news": scrape_hacker_news,
    "hugging_face": scrape_hugging_face,
    "reddit": scrape_reddit,
    "arxiv": scrape_arxiv,
    "papers_with_code": scrape_papers_with_code,
    "aws_genai": scrape_aws_genai,
    "github_genai_kb": scrape_github_genai_kb,
}
