"""Tests for all scrapers."""
import json
from unittest.mock import MagicMock, patch

import pytest

from brieflyai.scrapers.arxiv import scrape_arxiv
from brieflyai.scrapers.aws_genai import scrape_aws_genai
from brieflyai.scrapers.github_trending import scrape_github_trending
from brieflyai.scrapers.hacker_news import scrape_hacker_news
from brieflyai.scrapers.hugging_face import scrape_hugging_face
from brieflyai.scrapers.papers_with_code import scrape_papers_with_code
from brieflyai.scrapers.reddit import scrape_reddit


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_response(status_code=200, json_data=None, text=""):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data if json_data is not None else {}
    resp.text = text
    return resp


# ---------------------------------------------------------------------------
# GitHub Trending
# ---------------------------------------------------------------------------

GITHUB_HTML = """
<html><body>
<article class="Box-row">
  <h2><a href="/user/llm-project">user/llm-project</a></h2>
  <p>A large language model toolkit</p>
  <span itemprop="programmingLanguage">Python</span>
  <a class="Link--muted">1,234</a>
</article>
<article class="Box-row">
  <h2><a href="/user/notai-project">user/notai-project</a></h2>
  <p>A web framework for Go</p>
  <span itemprop="programmingLanguage">Go</span>
  <a class="Link--muted">500</a>
</article>
</body></html>
"""


class TestGithubTrending:
    @patch("brieflyai.scrapers.github_trending.requests.get")
    def test_returns_ai_repos_only(self, mock_get):
        mock_get.return_value = _make_response(text=GITHUB_HTML)
        results = scrape_github_trending(max_items=5)
        titles = [r["title"] for r in results]
        assert "user/llm-project" in titles
        assert "user/notai-project" not in titles

    @patch("brieflyai.scrapers.github_trending.requests.get")
    def test_result_schema(self, mock_get):
        mock_get.return_value = _make_response(text=GITHUB_HTML)
        results = scrape_github_trending(max_items=5)
        assert len(results) >= 1
        r = results[0]
        assert r["source"] == "GitHub Trending"
        assert r["url"].startswith("https://github.com/")
        assert "title" in r and "description" in r and "metadata" in r

    @patch("brieflyai.scrapers.github_trending.requests.get")
    def test_respects_max_items(self, mock_get):
        # Build HTML with many AI repos
        articles = "\n".join(
            f'<article class="Box-row"><h2><a href="/u/llm{i}">u/llm{i}</a></h2>'
            f'<p>llm project {i}</p>'
            f'<span itemprop="programmingLanguage">Python</span></article>'
            for i in range(20)
        )
        mock_get.return_value = _make_response(text=f"<html><body>{articles}</body></html>")
        results = scrape_github_trending(max_items=3)
        assert len(results) <= 3

    @patch("brieflyai.scrapers.github_trending.requests.get")
    def test_http_error_returns_empty(self, mock_get):
        mock_get.return_value = _make_response(status_code=503)
        results = scrape_github_trending()
        assert results == []


# ---------------------------------------------------------------------------
# Hacker News
# ---------------------------------------------------------------------------

class TestHackerNews:
    @patch("brieflyai.scrapers.hacker_news.requests.get")
    def test_filters_ai_stories(self, mock_get):
        top_resp = _make_response(json_data=[1, 2, 3])
        story_ai = _make_response(json_data={"type": "story", "title": "OpenAI releases new model", "score": 100, "descendants": 50})
        story_other = _make_response(json_data={"type": "story", "title": "New JavaScript framework released", "score": 200, "descendants": 80})
        story_ai2 = _make_response(json_data={"type": "story", "title": "Claude 4 benchmarks", "score": 90, "descendants": 30})
        mock_get.side_effect = [top_resp, story_ai, story_other, story_ai2]

        results = scrape_hacker_news(max_items=10)
        titles = [r["title"] for r in results]
        assert "OpenAI releases new model" in titles
        assert "Claude 4 benchmarks" in titles
        assert "New JavaScript framework released" not in titles

    @patch("brieflyai.scrapers.hacker_news.requests.get")
    def test_result_schema(self, mock_get):
        mock_get.side_effect = [
            _make_response(json_data=[42]),
            _make_response(json_data={"type": "story", "title": "LLM agent framework", "url": "https://example.com", "score": 50, "descendants": 10}),
        ]
        results = scrape_hacker_news(max_items=5)
        assert len(results) == 1
        r = results[0]
        assert r["source"] == "Hacker News"
        assert "score" in r["metadata"]
        assert "comments" in r["metadata"]

    @patch("brieflyai.scrapers.hacker_news.requests.get")
    def test_top_stories_http_error_returns_empty(self, mock_get):
        mock_get.return_value = _make_response(status_code=500)
        assert scrape_hacker_news() == []

    @patch("brieflyai.scrapers.hacker_news.requests.get")
    def test_skips_non_story_items(self, mock_get):
        mock_get.side_effect = [
            _make_response(json_data=[1]),
            _make_response(json_data={"type": "comment", "title": "AI comment", "score": 10}),
        ]
        assert scrape_hacker_news() == []

    @patch("brieflyai.scrapers.hacker_news.requests.get")
    def test_respects_max_items(self, mock_get):
        ids = list(range(20))
        story = {"type": "story", "title": "GPT update", "score": 10, "descendants": 5}
        mock_get.side_effect = [_make_response(json_data=ids)] + [_make_response(json_data=story)] * 20
        results = scrape_hacker_news(max_items=3)
        assert len(results) <= 3


# ---------------------------------------------------------------------------
# Hugging Face
# ---------------------------------------------------------------------------

class TestHuggingFace:
    @patch("brieflyai.scrapers.hugging_face.requests.get")
    def test_returns_models_and_spaces(self, mock_get):
        models_resp = _make_response(json_data=[
            {"repoData": {"id": "org/model-a", "description": "A fast LLM"}},
            {"repoData": {"id": "org/model-b", "description": ""}},
        ])
        spaces_resp = _make_response(json_data=[
            {"id": "user/space-x", "cardData": {"short_description": "Cool demo"}, "likes": 100},
        ])
        mock_get.side_effect = [models_resp, spaces_resp]

        results = scrape_hugging_face(max_items=10)
        sources = {r["source"] for r in results}
        assert "Hugging Face Models" in sources
        assert "Hugging Face Spaces" in sources

    @patch("brieflyai.scrapers.hugging_face.requests.get")
    def test_result_schema(self, mock_get):
        mock_get.side_effect = [
            _make_response(json_data=[{"repoData": {"id": "a/b", "description": "desc"}}]),
            _make_response(json_data=[]),
        ]
        results = scrape_hugging_face(max_items=5)
        r = results[0]
        assert r["url"].startswith("https://huggingface.co/")
        assert "title" in r and "description" in r and "metadata" in r

    @patch("brieflyai.scrapers.hugging_face.requests.get")
    def test_http_error_returns_empty(self, mock_get):
        mock_get.return_value = _make_response(status_code=503)
        assert scrape_hugging_face() == []

    @patch("brieflyai.scrapers.hugging_face.requests.get")
    def test_respects_max_items(self, mock_get):
        models = [{"repoData": {"id": f"org/m{i}", "description": ""}} for i in range(20)]
        mock_get.side_effect = [
            _make_response(json_data=models),
            _make_response(json_data=[]),
        ]
        results = scrape_hugging_face(max_items=4)
        assert len(results) <= 4


# ---------------------------------------------------------------------------
# Reddit
# ---------------------------------------------------------------------------

def _reddit_post(title, score=100, subreddit="MachineLearning"):
    return {
        "data": {
            "title": title,
            "permalink": f"/r/{subreddit}/comments/abc/test/",
            "selftext": "Some content",
            "url": "https://example.com",
            "score": score,
            "num_comments": 20,
            "stickied": False,
        }
    }


class TestReddit:
    @patch("brieflyai.scrapers.reddit.requests.get")
    def test_returns_posts(self, mock_get):
        # Scraper iterates over 4 subreddits; same mock returns 2 posts each = 8 total
        posts = [_reddit_post("New LLM released", score=500), _reddit_post("Research paper", score=200)]
        mock_get.return_value = _make_response(json_data={"data": {"children": posts}})
        results = scrape_reddit(max_items=10)
        assert len(results) == 8

    @patch("brieflyai.scrapers.reddit.requests.get")
    def test_result_schema(self, mock_get):
        mock_get.return_value = _make_response(json_data={"data": {"children": [_reddit_post("AI update")]}})
        results = scrape_reddit(max_items=5)
        r = results[0]
        assert r["source"].startswith("Reddit r/")
        assert r["url"].startswith("https://reddit.com")
        assert "score" in r["metadata"]
        assert "subreddit" in r["metadata"]

    @patch("brieflyai.scrapers.reddit.requests.get")
    def test_skips_stickied_posts(self, mock_get):
        stickied = {"data": {**_reddit_post("Stickied")["data"], "stickied": True}}
        normal = _reddit_post("Normal post")
        mock_get.return_value = _make_response(json_data={"data": {"children": [stickied, normal]}})
        results = scrape_reddit(max_items=10)
        assert all(r["title"] != "Stickied" for r in results)

    @patch("brieflyai.scrapers.reddit.requests.get")
    def test_sorted_by_score(self, mock_get):
        posts = [_reddit_post("Low", score=10), _reddit_post("High", score=999)]
        mock_get.return_value = _make_response(json_data={"data": {"children": posts}})
        results = scrape_reddit(max_items=10)
        assert results[0]["title"] == "High"

    @patch("brieflyai.scrapers.reddit.requests.get")
    def test_http_error_skips_subreddit(self, mock_get):
        mock_get.return_value = _make_response(status_code=429)
        results = scrape_reddit(max_items=5)
        assert results == []

    @patch("brieflyai.scrapers.reddit.requests.get")
    def test_respects_max_items(self, mock_get):
        posts = [_reddit_post(f"Post {i}", score=i) for i in range(30)]
        mock_get.return_value = _make_response(json_data={"data": {"children": posts}})
        results = scrape_reddit(max_items=5)
        assert len(results) <= 5


# ---------------------------------------------------------------------------
# arXiv
# ---------------------------------------------------------------------------

def _make_feedparser_entry(title, summary, link, authors=None, tags=None, published="2026-01-01"):
    entry = MagicMock()
    entry.get = lambda key, default="": {
        "title": title,
        "summary": summary,
        "link": link,
        "authors": authors or [{"name": "Alice"}, {"name": "Bob"}],
        "tags": tags or [{"term": "cs.AI"}],
        "published": published,
    }.get(key, default)
    return entry


class TestArxiv:
    @patch("brieflyai.scrapers.arxiv.feedparser.parse")
    def test_returns_papers(self, mock_parse):
        feed = MagicMock()
        feed.entries = [
            _make_feedparser_entry("Paper A", "Summary A", "https://arxiv.org/abs/1"),
            _make_feedparser_entry("Paper B", "Summary B", "https://arxiv.org/abs/2"),
        ]
        mock_parse.return_value = feed
        results = scrape_arxiv(max_items=5)
        assert len(results) == 2

    @patch("brieflyai.scrapers.arxiv.feedparser.parse")
    def test_result_schema(self, mock_parse):
        feed = MagicMock()
        feed.entries = [_make_feedparser_entry("Test Paper", "Abstract here", "https://arxiv.org/abs/1")]
        mock_parse.return_value = feed
        results = scrape_arxiv(max_items=5)
        r = results[0]
        assert r["source"] == "arXiv"
        assert r["title"] == "Test Paper"
        assert "authors" in r["metadata"]
        assert "categories" in r["metadata"]

    @patch("brieflyai.scrapers.arxiv.feedparser.parse")
    def test_description_truncated_to_300(self, mock_parse):
        long_summary = "x" * 500
        feed = MagicMock()
        feed.entries = [_make_feedparser_entry("T", long_summary, "https://arxiv.org/abs/1")]
        mock_parse.return_value = feed
        results = scrape_arxiv(max_items=5)
        assert len(results[0]["description"]) <= 300

    @patch("brieflyai.scrapers.arxiv.feedparser.parse")
    def test_et_al_for_many_authors(self, mock_parse):
        authors = [{"name": f"Author{i}"} for i in range(5)]
        feed = MagicMock()
        feed.entries = [_make_feedparser_entry("T", "S", "https://arxiv.org/abs/1", authors=authors)]
        mock_parse.return_value = feed
        results = scrape_arxiv(max_items=5)
        assert "et al." in results[0]["metadata"]["authors"]

    @patch("brieflyai.scrapers.arxiv.feedparser.parse")
    def test_respects_max_items(self, mock_parse):
        feed = MagicMock()
        feed.entries = [_make_feedparser_entry(f"Paper {i}", "S", f"https://arxiv.org/abs/{i}") for i in range(20)]
        mock_parse.return_value = feed
        results = scrape_arxiv(max_items=3)
        assert len(results) <= 3


# ---------------------------------------------------------------------------
# Papers With Code
# ---------------------------------------------------------------------------

class TestPapersWithCode:
    @patch("brieflyai.scrapers.papers_with_code.requests.get")
    def test_returns_papers(self, mock_get):
        data = [
            {"paper": {"id": "2401.00001", "title": "P1", "summary": "S1", "authors": [{"name": "A"}], "upvotes": 10}, "numComments": 2},
            {"paper": {"id": "2401.00002", "title": "P2", "summary": "S2", "authors": [], "upvotes": 5}, "numComments": 0},
        ]
        mock_get.return_value = _make_response(json_data=data)
        results = scrape_papers_with_code(max_items=5)
        assert len(results) == 2

    @patch("brieflyai.scrapers.papers_with_code.requests.get")
    def test_result_schema(self, mock_get):
        data = [{"paper": {"id": "2401.00001", "title": "Test Paper", "summary": "Abstract", "authors": [{"name": "A"}, {"name": "B"}], "upvotes": 20}, "numComments": 3}]
        mock_get.return_value = _make_response(json_data=data)
        results = scrape_papers_with_code(max_items=5)
        r = results[0]
        assert r["source"] == "Papers With Code"
        assert r["url"] == "https://huggingface.co/papers/2401.00001"
        assert "upvotes" in r["metadata"]
        assert "arxiv_id" in r["metadata"]

    @patch("brieflyai.scrapers.papers_with_code.requests.get")
    def test_http_error_returns_empty(self, mock_get):
        mock_get.return_value = _make_response(status_code=503)
        assert scrape_papers_with_code() == []

    @patch("brieflyai.scrapers.papers_with_code.requests.get")
    def test_description_truncated_to_300(self, mock_get):
        data = [{"paper": {"id": "1", "title": "T", "summary": "x" * 500, "authors": [], "upvotes": 0}, "numComments": 0}]
        mock_get.return_value = _make_response(json_data=data)
        results = scrape_papers_with_code()
        assert len(results[0]["description"]) <= 300


# ---------------------------------------------------------------------------
# AWS GenAI
# ---------------------------------------------------------------------------

def _make_aws_entry(title, summary, link="https://aws.amazon.com/about-aws/whats-new/1/", published="Mon, 13 Apr 2026 00:00:00 +0000"):
    entry = MagicMock()
    entry.get = lambda key, default="": {
        "title": title,
        "summary": summary,
        "link": link,
        "published": published,
    }.get(key, default)
    return entry


class TestAwsGenai:
    @patch("brieflyai.scrapers.aws_genai.feedparser.parse")
    def test_filters_ai_entries(self, mock_parse):
        feed = MagicMock()
        feed.entries = [
            _make_aws_entry("Amazon Bedrock adds new models", "Bedrock now supports..."),
            _make_aws_entry("New EC2 instance type", "Introducing C7i instances for compute..."),
            _make_aws_entry("AWS SageMaker update", "SageMaker now supports..."),
        ]
        mock_parse.return_value = feed
        results = scrape_aws_genai(max_items=10)
        titles = [r["title"] for r in results]
        assert "Amazon Bedrock adds new models" in titles
        assert "AWS SageMaker update" in titles
        assert "New EC2 instance type" not in titles

    @patch("brieflyai.scrapers.aws_genai.feedparser.parse")
    def test_result_schema(self, mock_parse):
        feed = MagicMock()
        feed.entries = [_make_aws_entry("Amazon Q update", "Amazon Q now supports agents")]
        mock_parse.return_value = feed
        results = scrape_aws_genai(max_items=5)
        r = results[0]
        assert r["source"] == "AWS GenAI Updates"
        assert "published" in r["metadata"]
        assert "title" in r and "url" in r and "description" in r

    @patch("brieflyai.scrapers.aws_genai.feedparser.parse")
    def test_respects_max_items(self, mock_parse):
        feed = MagicMock()
        feed.entries = [_make_aws_entry(f"Bedrock update {i}", "bedrock feature") for i in range(20)]
        mock_parse.return_value = feed
        results = scrape_aws_genai(max_items=3)
        assert len(results) <= 3

    @patch("brieflyai.scrapers.aws_genai.feedparser.parse")
    def test_description_truncated_to_300(self, mock_parse):
        feed = MagicMock()
        feed.entries = [_make_aws_entry("Bedrock", "bedrock " + "x" * 500)]
        mock_parse.return_value = feed
        results = scrape_aws_genai(max_items=5)
        assert len(results[0]["description"]) <= 300


# ---------------------------------------------------------------------------
# KOL Tracker
# ---------------------------------------------------------------------------

from brieflyai.scrapers.kol_tracker import make_kol_scraper


def _make_kol_entry(title="Post title", link="https://example.com/post", summary="Post summary", published="Mon, 14 Apr 2026 00:00:00 +0000"):
    entry = MagicMock()
    entry.get = lambda key, default="": {
        "title": title,
        "link": link,
        "summary": summary,
        "published": published,
    }.get(key, default)
    return entry


def _make_kol_feed(entries):
    feed = MagicMock()
    feed.entries = entries
    return feed


class TestKolTracker:
    def test_empty_kol_list_returns_empty(self):
        scrape_kols = make_kol_scraper([])
        assert scrape_kols() == []

    @patch("brieflyai.scrapers.kol_tracker.feedparser.parse")
    def test_blog_only_kol(self, mock_parse):
        mock_parse.return_value = _make_kol_feed([_make_kol_entry(title="Blog post")])

        scrape_kols = make_kol_scraper([{"name": "Simon Willison", "blog_rss": "https://simonwillison.net/atom/"}])
        results = scrape_kols(max_items=5)

        assert len(results) == 1
        assert results[0]["source"] == "Blog/Simon Willison"
        assert results[0]["metadata"]["type"] == "blog_post"

    @patch("brieflyai.scrapers.kol_tracker.feedparser.parse")
    def test_youtube_only_kol(self, mock_parse):
        mock_parse.return_value = _make_kol_feed([_make_kol_entry(title="YouTube video")])

        scrape_kols = make_kol_scraper([{"name": "Fireship", "youtube_rss": "https://www.youtube.com/feeds/videos.xml?channel_id=UCsBjURrPoezykLs9EqgamOA"}])
        results = scrape_kols(max_items=5)

        assert len(results) == 1
        assert results[0]["source"] == "YouTube/Fireship"
        assert results[0]["metadata"]["type"] == "youtube_video"

    @patch("brieflyai.scrapers.kol_tracker.feedparser.parse")
    def test_all_sources_kol(self, mock_parse):
        mock_parse.return_value = _make_kol_feed([_make_kol_entry()])

        kol = {
            "name": "Test KOL",
            "blog_rss": "https://blog.example.com/rss",
            "youtube_rss": "https://www.youtube.com/feeds/videos.xml?channel_id=ABC",
        }
        scrape_kols = make_kol_scraper([kol])
        results = scrape_kols(max_items=10)

        sources = {r["source"] for r in results}
        assert "Blog/Test KOL" in sources
        assert "YouTube/Test KOL" in sources

    # --- General ---

    @patch("brieflyai.scrapers.kol_tracker.feedparser.parse")
    def test_respects_max_items(self, mock_parse):
        entries = [_make_kol_entry(title=f"Post {i}") for i in range(5)]
        mock_parse.return_value = _make_kol_feed(entries)

        kols = [{"name": f"KOL {i}", "blog_rss": f"https://blog{i}.example.com/rss"} for i in range(3)]
        scrape_kols = make_kol_scraper(kols)
        results = scrape_kols(max_items=3)

        assert len(results) <= 3

    @patch("brieflyai.scrapers.kol_tracker.feedparser.parse")
    def test_result_schema(self, mock_parse):
        mock_parse.return_value = _make_kol_feed([_make_kol_entry()])

        scrape_kols = make_kol_scraper([{"name": "Simon Willison", "blog_rss": "https://simonwillison.net/atom/"}])
        results = scrape_kols(max_items=5)

        assert len(results) == 1
        r = results[0]
        for key in ("source", "title", "url", "description", "metadata"):
            assert key in r
        assert "author" in r["metadata"]
        assert "published" in r["metadata"]
        assert "type" in r["metadata"]

    @patch("brieflyai.scrapers.kol_tracker.feedparser.parse")
    def test_description_truncated_to_300(self, mock_parse):
        mock_parse.return_value = _make_kol_feed([_make_kol_entry(summary="x" * 500)])

        scrape_kols = make_kol_scraper([{"name": "Test", "blog_rss": "https://example.com/rss"}])
        results = scrape_kols(max_items=5)

        assert len(results[0]["description"]) <= 300
