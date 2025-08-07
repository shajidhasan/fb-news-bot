"""
HackerNews News Fetcher - A simple, reliable news fetching module.
"""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from enum import Enum

import aiohttp


class TimeFilter(Enum):
    """Time filter options for news fetching."""

    LAST_HOUR = "1h"
    LAST_6_HOURS = "6h"
    LAST_12_HOURS = "12h"
    LAST_24_HOURS = "24h"
    LAST_3_DAYS = "3d"
    LAST_WEEK = "7d"
    LAST_MONTH = "30d"
    ALL_TIME = "all"


@dataclass
class NewsArticle:
    """Standardized news article structure."""

    title: str
    url: str
    published_at: datetime
    description: Optional[str] = None
    author: Optional[str] = None
    score: Optional[int] = None
    comments_count: Optional[int] = None
    article_id: Optional[int] = None

    def is_within_time_range(self, time_filter: TimeFilter) -> bool:
        """Check if article is within the specified time range."""
        if time_filter == TimeFilter.ALL_TIME:
            return True

        now = datetime.now()
        time_delta_map = {
            TimeFilter.LAST_HOUR: timedelta(hours=1),
            TimeFilter.LAST_6_HOURS: timedelta(hours=6),
            TimeFilter.LAST_12_HOURS: timedelta(hours=12),
            TimeFilter.LAST_24_HOURS: timedelta(hours=24),
            TimeFilter.LAST_3_DAYS: timedelta(days=3),
            TimeFilter.LAST_WEEK: timedelta(days=7),
            TimeFilter.LAST_MONTH: timedelta(days=30),
        }

        delta = time_delta_map.get(time_filter)
        if delta:
            return self.published_at >= (now - delta)
        return True


class HackerNewsFetcher:
    """HackerNews API fetcher - completely free, no API key required."""

    BASE_URL = "https://hacker-news.firebaseio.com/v0"

    async def get_top_stories(
        self,
        limit: int = 10,
        time_filter: TimeFilter = TimeFilter.ALL_TIME,
        min_score: Optional[int] = None,
    ) -> List[NewsArticle]:
        """Fetch top stories from HackerNews with filtering options."""
        return await self._fetch_stories("topstories", limit, time_filter, min_score)

    async def get_new_stories(
        self,
        limit: int = 10,
        time_filter: TimeFilter = TimeFilter.ALL_TIME,
        min_score: Optional[int] = None,
    ) -> List[NewsArticle]:
        """Fetch newest stories from HackerNews with filtering options."""
        return await self._fetch_stories("newstories", limit, time_filter, min_score)

    async def _fetch_stories(
        self,
        endpoint: str,
        limit: int,
        time_filter: TimeFilter = TimeFilter.ALL_TIME,
        min_score: Optional[int] = None,
    ) -> List[NewsArticle]:
        """Generic method to fetch stories from any HackerNews endpoint with filtering."""
        async with aiohttp.ClientSession() as session:
            try:
                # Get story IDs
                async with session.get(f"{self.BASE_URL}/{endpoint}.json") as response:
                    if response.status != 200:
                        raise Exception(
                            f"Failed to fetch {endpoint}: {response.status}"
                        )
                    story_ids = await response.json()

                # Fetch more stories initially to account for filtering
                # We'll fetch up to 3x the limit to ensure we have enough after filtering
                fetch_limit = min(
                    len(story_ids),
                    limit * 3
                    if time_filter != TimeFilter.ALL_TIME or min_score
                    else limit,
                )

                # Create tasks for concurrent fetching
                tasks = []
                for story_id in story_ids[:fetch_limit]:
                    task = self._fetch_single_story(session, story_id)
                    tasks.append(task)

                # Execute all tasks concurrently
                results = await asyncio.gather(*tasks, return_exceptions=True)

                # Collect successful results
                articles = []
                for result in results:
                    if isinstance(result, NewsArticle):
                        articles.append(result)
                    elif isinstance(result, Exception):
                        print(f"Error fetching story: {result}")

                # Apply filters
                filtered_articles = self._apply_filters(
                    articles, time_filter, min_score
                )

                # Return limited results (sorted by score by default)
                filtered_articles.sort(key=lambda x: x.score or 0, reverse=True)
                return filtered_articles[:limit]

            except Exception as e:
                print(f"Error fetching {endpoint}: {e}")
                return []

    def _apply_filters(
        self,
        articles: List[NewsArticle],
        time_filter: TimeFilter,
        min_score: Optional[int],
    ) -> List[NewsArticle]:
        """Apply time and score filters to articles."""
        filtered = articles

        # Apply time filter
        if time_filter != TimeFilter.ALL_TIME:
            filtered = [
                article
                for article in filtered
                if article.is_within_time_range(time_filter)
            ]

        # Apply minimum score filter
        if min_score is not None:
            filtered = [
                article for article in filtered if (article.score or 0) >= min_score
            ]

        return filtered

    async def _fetch_single_story(
        self, session: aiohttp.ClientSession, story_id: int
    ) -> Optional[NewsArticle]:
        """Fetch a single story by ID."""
        try:
            async with session.get(f"{self.BASE_URL}/item/{story_id}.json") as response:
                if response.status == 200:
                    story_data = await response.json()
                    if story_data and story_data.get("type") == "story":
                        return self._parse_story(story_data)
        except Exception as e:
            print(f"Error fetching story {story_id}: {e}")
        return None

    def _parse_story(self, story_data: Dict[str, Any]) -> Optional[NewsArticle]:
        """Parse HackerNews story data into NewsArticle."""
        try:
            # Get URL - use HN discussion if no external URL
            url = story_data.get("url")
            if not url:
                url = f"https://news.ycombinator.com/item?id={story_data.get('id')}"

            # Parse description from text field
            description = None
            if story_data.get("text"):
                # Strip HTML tags and truncate
                text = story_data.get("text", "")
                # Simple HTML tag removal
                import re

                text = re.sub(r"<[^>]+>", "", text)
                text = re.sub(r"&#x27;", "'", text)  # Replace HTML entity
                description = text[:200] + "..." if len(text) > 200 else text

            return NewsArticle(
                title=story_data.get("title", ""),
                url=url,
                published_at=datetime.fromtimestamp(story_data.get("time", 0)),
                description=description,
                author=story_data.get("by"),
                score=story_data.get("score"),
                comments_count=story_data.get("descendants", 0),
                article_id=story_data.get("id"),
            )
        except Exception as e:
            print(f"Error parsing story: {e}")
            return None
