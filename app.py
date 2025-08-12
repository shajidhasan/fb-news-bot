"""
FastAPI Web Application for FB News Bot
Provides REST API endpoints for news fetching and Facebook posting functionality.
"""

import os
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from dotenv import load_dotenv

from src.news_fetcher import HackerNewsFetcher, TimeFilter
from src.article_summarizer import ArticleSummarizer
from src.image_generator import HeadlineImageGenerator
from src.facebook_poster import FacebookPoster

# Load environment variables
load_dotenv(".env")

# Security
security = HTTPBearer()

# Global instances (initialized during startup)
news_fetcher: Optional[HackerNewsFetcher] = None
summarizer: Optional[ArticleSummarizer] = None
image_generator: Optional[HeadlineImageGenerator] = None
facebook_poster: Optional[FacebookPoster] = None


# Pydantic Models
class Article(BaseModel):
    """Article model for API responses."""

    title: str
    url: str
    score: Optional[int] = None
    domain: str


class NewsResponse(BaseModel):
    """Response model for news endpoint."""

    articles: List[Article]
    total_count: int


class PublishRequest(BaseModel):
    """Request model for publishing an article."""

    url: HttpUrl


class PublishResponse(BaseModel):
    """Response model for publish endpoint."""

    success: bool
    message: str
    post_id: Optional[str] = None
    image_path: Optional[str] = None


class StatusResponse(BaseModel):
    """Response model for status endpoint."""

    status: str
    authenticated: bool
    message: str


class ErrorResponse(BaseModel):
    """Error response model."""

    error: str
    detail: Optional[str] = None


# Authentication
async def verify_api_key(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> bool:
    """Verify the API key from the Authorization header."""
    expected_key = os.getenv("API_KEY")
    if not expected_key or expected_key == "your_secure_api_key_here":
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="API key not configured on server",
        )

    if credentials.credentials != expected_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key"
        )
    return True


def extract_domain(url: str) -> str:
    """Extract domain name from URL."""
    return (
        str(url)
        .replace("https://", "")
        .replace("http://", "")
        .replace("www.", "")
        .split("/")[0]
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    global news_fetcher, summarizer, image_generator, facebook_poster

    print("🚀 Initializing FB News Bot services...")

    try:
        # Initialize services
        news_fetcher = HackerNewsFetcher()
        summarizer = ArticleSummarizer()
        image_generator = HeadlineImageGenerator()
        facebook_poster = FacebookPoster()

        print("✅ All services initialized successfully!")

    except Exception as e:
        print(f"❌ Service initialization failed: {e}")
        print("💡 Check your environment variables in .env file")
        raise

    yield

    print("🛑 Shutting down FB News Bot services...")


# Create FastAPI app
app = FastAPI(
    title="FB News Bot API",
    description="REST API for news fetching and automated Facebook posting with AI-generated content",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    # Allows cookies and authorization headers. Essential for your security dependency.
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],  # Allows all headers (e.g., Authorization)
)


@app.get("/", response_model=StatusResponse)
async def index(authenticated: bool = Depends(verify_api_key)):
    """
    Index endpoint to check server status and authentication.
    """
    return StatusResponse(
        status="running",
        authenticated=authenticated,
        message="FB News Bot API is running and you are authenticated!",
    )


@app.get("/news", response_model=NewsResponse)
async def get_latest_news(
    limit: int = 50,
    min_score: int = 10,
    time_filter: str = "24h",
    authenticated: bool = Depends(verify_api_key),
):
    """
    Get latest news articles from Hacker News.

    - **limit**: Number of articles to return (default: 50, max: 100)
    - **min_score**: Minimum score threshold (default: 30)
    - **time_filter**: Time filter - "24h", "week", or "all" (default: "24h")
    """
    if not news_fetcher:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="News fetcher not initialized",
        )

    # Validate parameters
    if limit > 100:
        limit = 100

    # Map time filter string to enum
    time_filter_map = {
        "24h": TimeFilter.LAST_24_HOURS,
        "week": TimeFilter.LAST_WEEK,
        "all": TimeFilter.ALL_TIME,
    }

    filter_enum = time_filter_map.get(time_filter, TimeFilter.LAST_24_HOURS)

    try:
        articles = await news_fetcher.get_new_stories(
            limit=limit, time_filter=filter_enum, min_score=min_score
        )

        # Convert to API model
        api_articles = [
            Article(
                title=article.title,
                url=article.url,
                score=article.score,
                domain=extract_domain(article.url),
            )
            for article in articles
        ]

        return NewsResponse(articles=api_articles, total_count=len(api_articles))

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch news: {str(e)}",
        )


@app.post("/publish", response_model=PublishResponse)
async def publish_article(
    request: PublishRequest, authenticated: bool = Depends(verify_api_key)
):
    """
    Publish an article to Facebook after summarizing and generating an image.

    This endpoint will:
    1. Summarize the article content
    2. Generate an AI image based on the headline
    3. Post to Facebook with the summary as caption
    4. Add a comment with the original article URL
    """
    if not all([summarizer, image_generator, facebook_poster]):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Required services not initialized",
        )

    try:
        url_str = str(request.url)

        # Generate summary
        print(f"📝 Summarizing article: {url_str}")
        if summarizer is None or image_generator is None or facebook_poster is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="One or more services not initialized",
            )
        summary_result = await summarizer.summarize_url(url_str)
        if summary_result.error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to summarize article: {summary_result.error}",
            )

        # Generate image
        print(f"🎨 Generating image for: {summary_result.headline}")
        image_result = await image_generator.generate_image(
            headline=summary_result.headline, source_domain=extract_domain(
                url_str)
        )
        if not image_result.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to generate image: {image_result.error}",
            )

        # Post to Facebook
        print("📤 Posting to Facebook...")
        if image_result.image_path is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate image: image path is None",
            )
        post_result = facebook_poster.post_image(
            image_path=image_result.image_path,
            caption="More info in the comments 👇🏼",
        )
        if not post_result.success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to post to Facebook: {post_result.error}",
            )

        # Add comment with URL
        print("💬 Adding comment with article summary & URL...")
        comment_text = f"{summary_result.summary}\n\nRead more here: {url_str}"
        if post_result.post_id is not None:
            comment_result = facebook_poster.add_comment(
                post_id=post_result.post_id, comment_text=comment_text
            )
            if not comment_result.success:
                print(
                    f"⚠️ Warning: Failed to add comment: {comment_result.error}")
        else:
            print("⚠️ Warning: Cannot add comment - post_id is None")

        return PublishResponse(
            success=True,
            message="Article published successfully to Facebook!",
            post_id=post_result.post_id,
            image_path=image_result.image_path,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Unexpected error during publishing: {str(e)}",
        )


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler."""
    return {"error": exc.detail, "status_code": exc.status_code}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, log_level="info")
