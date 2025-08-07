"""
Article Summarizer Module - Extract and summarize web articles using Gemini AI.
"""

import re
import os
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple, Dict, Any
import logging
import trafilatura
from trafilatura.settings import use_config
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from dotenv import load_dotenv


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ArticleSummary(BaseModel):
    """Pydantic model for structured AI summary output."""

    headline: str = Field(
        description="Clickbait headline that is attention-grabbing, 8-15 words, uses emotional triggers, and is accurate to the content"
    )
    summary: str = Field(
        description="Concise 3-4 sentence summary that captures main points, uses conversational tone, and includes key insights"
    )


@dataclass
class SummaryResult:
    """Container for summarization results."""

    headline: str
    summary: str
    original_url: str
    original_title: Optional[str] = None
    word_count: Optional[int] = None
    language: str = "en"
    error: Optional[str] = None


class ArticleSummarizer:
    """
    Article summarizer using readability-lxml and Google Gemini AI.

    Features:
    - Clean HTML content extraction
    - Multi-language support
    - Clickbait headline generation
    - Concise summary creation
    - Error handling and validation
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """
        Initialize the summarizer with Gemini API credentials.

        Args:
            api_key: Google Gemini API key (if None, loads from environment)
            model: Gemini model to use (if None, uses default)
        """
        # Load environment variables
        load_dotenv()

        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or os.getenv("DEFAULT_MODEL", "gemini-1.5-flash")
        self.default_language = os.getenv("DEFAULT_LANGUAGE", "en")

        if not self.api_key:
            raise ValueError(
                "Gemini API key is required. Set GEMINI_API_KEY in .env file or pass api_key parameter."
            )

        self._setup_gemini()
        self._setup_trafilatura_config()

    def _load_prompt_template(self, template_name: str) -> str:
        """
        Load a prompt template from markdown file.

        Args:
            template_name: Name of the template file (without .md extension)

        Returns:
            Template content as string
        """
        try:
            # Get the directory where this file is located
            current_dir = os.path.dirname(os.path.abspath(__file__))
            # Go up two levels to reach project root, then into prompts
            prompts_dir = os.path.join(current_dir, "..", "..", "prompts")
            template_path = os.path.join(prompts_dir, f"{template_name}.md")

            with open(template_path, "r", encoding="utf-8") as f:
                return f.read()

        except FileNotFoundError:
            logger.error(
                f"Prompt template '{template_name}.md' not found in prompts directory"
            )
            raise Exception(f"Missing prompt template: {template_name}.md")
        except Exception as e:
            logger.error(f"Error loading prompt template '{template_name}': {e}")
            raise Exception(f"Failed to load prompt template: {e}")

    def _setup_gemini(self):
        """Setup Gemini client with API key."""
        try:
            self.client = genai.Client(api_key=self.api_key)
            logger.info(f"Gemini client initialized with model: {self.model}")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            raise

    def _setup_trafilatura_config(self):
        """Setup Trafilatura configuration with custom user agents."""
        try:
            # Get the directory where this file is located
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(current_dir, "trafilatura.cfg")

            # Load the configuration if file exists
            if os.path.exists(config_path):
                self.trafilatura_config = use_config(config_path)
                logger.info(f"Trafilatura configuration loaded from: {config_path}")
            else:
                logger.warning(f"Trafilatura config file not found at: {config_path}")
                self.trafilatura_config = None
        except Exception as e:
            logger.error(f"Failed to load Trafilatura configuration: {e}")
            self.trafilatura_config = None

    async def summarize_url(
        self,
        url: str,
        language: Optional[str] = None,
    ) -> SummaryResult:
        """
        Summarize an article from a URL.

        Args:
            url: URL of the article to summarize
            language: Target language for summary (uses config default if None)

        Returns:
            SummaryResult with headline, summary, and metadata
        """
        # Use defaults if not provided
        language = language or self.default_language

        try:
            # Extract content from URL
            content_data = await self._extract_content(url)

            if not content_data.get("markdown_content"):
                return SummaryResult(
                    headline="",
                    summary="",
                    original_url=url,
                    error="Failed to extract content from URL",
                )

            # Get the full markdown content with metadata
            markdown_content = content_data["markdown_content"]
            metadata = content_data.get("metadata", {})

            # Generate headline and summary using the full markdown content
            headline, summary = await self._generate_summary(markdown_content, language)

            return SummaryResult(
                headline=headline,
                summary=summary,
                original_url=url,
                original_title=metadata.get("title") if metadata else None,
                word_count=len(markdown_content.split()),
                language=language,
            )

        except Exception as e:
            logger.error(f"Error summarizing URL {url}: {e}")
            return SummaryResult(
                headline="", summary="", original_url=url, error=str(e)
            )

    async def test_content_parsing(self, url: str) -> Dict[str, Any]:
        """
        Test content parsing abilities from a URL without generating AI summaries.

        This method extracts and displays detailed information about the content
        parsing process for debugging and testing purposes.

        Args:
            url: URL to test content parsing on

        Returns:
            Dictionary containing parsing results, stats, and extracted content
        """
        try:
            logger.info(f"🧪 Testing content parsing for: {url}")

            # Extract content using the same method as summarization
            content_data = await self._extract_content(url)

            # Calculate statistics
            markdown_content = content_data["markdown_content"]
            metadata = content_data.get("metadata", {})
            title = metadata.get("title", "") if metadata else ""

            stats = {
                "content_length": len(markdown_content),
                "word_count": len(markdown_content.split()),
                "character_count": len(markdown_content),
                "paragraph_count": len(
                    [p for p in markdown_content.split("\n\n") if p.strip()]
                ),
                "title_length": len(title),
                "has_title": bool(title.strip()),
            }

            # Extract first few sentences for preview
            sentences = markdown_content.split(". ")
            preview = ". ".join(sentences[:3]) + ("." if len(sentences) > 3 else "")
            if len(preview) > 300:
                preview = preview[:300] + "..."

            result = {
                "url": url,
                "success": True,
                "title": title,
                "content_preview": preview,
                "statistics": stats,
                "full_content": markdown_content,  # Include full content for testing
                "metadata": metadata,  # Include metadata for testing
                "timestamp": datetime.now().isoformat(),
            }

            # Log results
            logger.info("✅ Content parsing successful!")
            logger.info(
                f"📊 Statistics: {stats['word_count']} words, {stats['character_count']} characters"
            )
            logger.info(f"📝 Title: {title[:100]}{'...' if len(title) > 100 else ''}")

            return result

        except Exception as e:
            error_msg = f"Content parsing failed: {str(e)}"
            logger.error(f"❌ {error_msg}")

            return {
                "url": url,
                "success": False,
                "error": error_msg,
                "timestamp": datetime.now().isoformat(),
            }

    async def _extract_content(self, url: str) -> Dict[str, Any]:
        """
        Extract content and metadata from a URL using trafilatura.

        Args:
            url: URL to extract content from

        Returns:
            Dictionary with markdown content and extracted metadata
        """
        try:
            # Fetch the webpage using trafilatura with custom config
            if self.trafilatura_config:
                downloaded = trafilatura.fetch_url(url, config=self.trafilatura_config)
            else:
                downloaded = trafilatura.fetch_url(url)
            if not downloaded:
                raise Exception("Failed to download content from URL")

            # Extract content with metadata in markdown format using custom config
            if self.trafilatura_config:
                markdown_content = trafilatura.extract(
                    downloaded,
                    output_format="markdown",
                    with_metadata=True,
                    config=self.trafilatura_config,
                )
            else:
                markdown_content = trafilatura.extract(
                    downloaded, output_format="markdown", with_metadata=True
                )

            if not markdown_content:
                raise Exception("No content could be extracted from URL")

            # Extract metadata separately for additional info
            metadata_doc = trafilatura.extract_metadata(downloaded)

            # Convert metadata document to dictionary if it exists
            metadata = {}
            if metadata_doc:
                metadata = {
                    "title": getattr(metadata_doc, "title", None),
                    "author": getattr(metadata_doc, "author", None),
                    "date": getattr(metadata_doc, "date", None),
                    "description": getattr(metadata_doc, "description", None),
                    "sitename": getattr(metadata_doc, "sitename", None),
                    "hostname": getattr(metadata_doc, "hostname", None),
                }

            return {
                "markdown_content": markdown_content,
                "metadata": metadata,
                "url": url,
            }

        except Exception as e:
            logger.error(f"Error extracting content from {url}: {e}")
            raise Exception(f"Content extraction failed: {e}")

    async def _generate_summary(
        self, markdown_content: str, language: str
    ) -> Tuple[str, str]:
        """
        Generate headline and summary using Gemini AI with structured output.

        Args:
            markdown_content: Full markdown content with metadata from trafilatura
            language: Target language

        Returns:
            Tuple of (headline, summary)
        """
        try:
            # Build system instructions with language
            system_instruction = self._build_system_instruction(language)

            # Use the full markdown content directly (includes metadata and content)
            content_text = markdown_content

            # Generate content with structured output
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=content_text,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    response_schema=ArticleSummary,
                ),
            )
            # Parse the structured response
            if response.text is None:
                raise Exception("No response text received from AI model")

            headline, summary = self._parse_structured_response(response.text)

            return headline, summary

        except Exception as e:
            logger.error(f"Error generating summary with Gemini: {e}")
            raise Exception(f"AI generation failed: {e}")

    def _build_system_instruction(self, language: str) -> str:
        """
        Build system instruction with language specification from template.

        Args:
            language: Target language code

        Returns:
            System instruction string
        """
        language_names = {
            "en": "English",
            "es": "Spanish",
            "fr": "French",
            "de": "German",
            "it": "Italian",
            "pt": "Portuguese",
            "ru": "Russian",
            "zh": "Chinese",
            "ja": "Japanese",
            "ko": "Korean",
            "ar": "Arabic",
            "hi": "Hindi",
            "bn": "Bengali",
        }

        lang_name = language_names.get(language, "English")

        # Load template and substitute language
        template = self._load_prompt_template("system_instruction")
        system_instruction = template.format(language=lang_name)

        return system_instruction

    def _parse_structured_response(self, response_text: str) -> Tuple[str, str]:
        """
        Parse structured JSON response from Gemini.

        Args:
            response_text: JSON response from Gemini

        Returns:
            Tuple of (headline, summary)
        """
        try:
            import json

            # Parse the JSON response
            data = json.loads(response_text)

            # Extract from Pydantic structure
            headline = data.get("headline", "").strip()
            summary = data.get("summary", "").strip()

            # Clean up the extracted text
            headline = self._clean_generated_text(headline)
            summary = self._clean_generated_text(summary)

            # Fallback if parsing failed
            if not headline or not summary:
                logger.warning("Structured parsing failed, using fallback")
                return self._parse_response(response_text)

            return headline, summary

        except json.JSONDecodeError as e:
            logger.warning(f"JSON parsing failed: {e}, falling back to text parsing")
            return self._parse_response(response_text)
        except Exception as e:
            logger.error(f"Error parsing structured response: {e}")
            return "Article Summary", "Summary generation failed. Please try again."

    def _parse_response(self, response_text: str) -> Tuple[str, str]:
        """
        Parse Gemini response to extract headline and summary.

        Args:
            response_text: Raw response from Gemini

        Returns:
            Tuple of (headline, summary)
        """
        try:
            # Extract headline
            headline_match = re.search(
                r"HEADLINE:\s*(.+?)(?=\n|SUMMARY:)",
                response_text,
                re.IGNORECASE | re.DOTALL,
            )
            headline = headline_match.group(1).strip() if headline_match else ""

            # Extract summary
            summary_match = re.search(
                r"SUMMARY:\s*(.+?)$", response_text, re.IGNORECASE | re.DOTALL
            )
            summary = summary_match.group(1).strip() if summary_match else ""

            # Clean up the extracted text
            headline = self._clean_generated_text(headline)
            summary = self._clean_generated_text(summary)

            # Fallback if parsing failed
            if not headline or not summary:
                lines = [
                    line.strip() for line in response_text.split("\n") if line.strip()
                ]
                if len(lines) >= 2:
                    headline = lines[0]
                    summary = " ".join(lines[1:])
                else:
                    headline = "Article Summary"
                    summary = (
                        response_text[:200] + "..."
                        if len(response_text) > 200
                        else response_text
                    )

            return headline, summary

        except Exception as e:
            logger.error(f"Error parsing Gemini response: {e}")
            # Fallback response
            return "Article Summary", "Summary generation failed. Please try again."

    def _clean_generated_text(self, text: str) -> str:
        """Clean and format generated text."""
        if not text:
            return ""

        # Remove quotes and extra formatting
        text = text.strip("\"'`")

        # Remove common prefixes
        text = re.sub(r"^(headline:|summary:)\s*", "", text, flags=re.IGNORECASE)

        # Clean up whitespace
        text = re.sub(r"\s+", " ", text).strip()

        return text
