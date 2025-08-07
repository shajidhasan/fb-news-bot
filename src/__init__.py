"""
A modular application for fetching news and generating AI-powered summaries.
"""

from .news_fetcher import HackerNewsFetcher, TimeFilter, NewsArticle
from .article_summarizer import ArticleSummarizer, SummaryResult, ArticleSummary
from .image_generator import HeadlineImageGenerator, ImageGenerationResult
from .facebook_poster import FacebookPoster, PostResult, CommentResult

__all__ = [
    "HackerNewsFetcher",
    "TimeFilter",
    "NewsArticle",
    "ArticleSummarizer",
    "SummaryResult",
    "ArticleSummary",
    "HeadlineImageGenerator",
    "ImageGenerationResult",
    "FacebookPoster",
    "PostResult",
    "CommentResult",
]
