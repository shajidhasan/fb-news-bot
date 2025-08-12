"""
Headline to Image Module - Generate images from headlines.

This module takes headlines, dates, and source domains and generates
images using a custom HTML template and Playwright.
"""

import tempfile
import os
import shutil
from pathlib import Path
from typing import Optional
from dataclasses import dataclass
from datetime import datetime
from dotenv import load_dotenv

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("⚠️  Playwright not installed.")
    raise


@dataclass
class ImageGenerationResult:
    """Result of image generation."""

    success: bool
    image_path: Optional[str] = None
    error: Optional[str] = None


class HeadlineImageGenerator:
    """Generate images from headlines using HTML template and Playwright."""

    def __init__(self, template_path: Optional[str] = None):
        """
        Initialize the image generator.

        Args:
            template_path: Path to HTML template. Defaults to template from environment
        """
        # Load environment variables
        load_dotenv()

        self.template_path = template_path or self._get_default_template_path()

    def _get_default_template_path(self) -> str:
        """Get the default template path from environment or fallback."""
        # Get template from environment variable
        template_name = os.getenv("DEFAULT_TEMPLATE", "default.html")
        current_dir = Path(__file__).parent.parent.parent
        return str(current_dir / "templates" / template_name)

    def _format_date(self, date: Optional[datetime] = None) -> str:
        """
        Format date for display.

        Args:
            date: Date to format. Defaults to current date.

        Returns:
            Formatted date string
        """
        if date is None:
            date = datetime.now()
        return date.strftime("%b %d, %Y")

    async def generate_image(
        self,
        headline: str,
        date: Optional[datetime] = None,
        source_domain: str = "news.com",
        output_path: Optional[str] = None,
        render_width: int = 600,
        render_height: int = 600,
        output_scale_factor: int = 3,
    ) -> ImageGenerationResult:
        """
        Generate an image from a headline.

        Args:
            headline: The news headline.
            date: Date of the news (defaults to current date).
            source_domain: Source domain (e.g., techcrunch.com).
            output_path: Path to save the image (defaults to temp file).
            render_width: The width of the layout viewport in CSS pixels.
            render_height: The height of the layout viewport in CSS pixels.
            output_scale_factor: Multiplier for the output image resolution.
                                 e.g., a scale factor of 3 on a 600x600 viewport
                                 will produce an 1800x1800 image.
        Returns:
            ImageGenerationResult with success status and image path.
        """
        try:
            # Process inputs
            formatted_date = self._format_date(date)

            # Read template
            with open(self.template_path, "r", encoding="utf-8") as f:
                template_content = f.read()

            # Replace placeholders
            html_content = template_content.replace("{{DATE}}", formatted_date)
            html_content = html_content.replace("{{HEADLINE}}", headline)
            html_content = html_content.replace("{{SOURCE}}", source_domain)

            # Create temporary directory and HTML file
            temp_dir = tempfile.mkdtemp()
            temp_html_path = os.path.join(temp_dir, "template.html")

            # Write HTML content to temporary file
            with open(temp_html_path, "w", encoding="utf-8") as f:
                f.write(html_content)

            # Copy assets directory to temporary location if it exists
            template_dir = Path(self.template_path).parent
            assets_dir = template_dir / "assets"
            if assets_dir.exists():
                temp_assets_dir = os.path.join(temp_dir, "assets")
                shutil.copytree(str(assets_dir), temp_assets_dir)

            # Generate output path if not provided
            if output_path is None:
                output_dir = Path("generated_images")
                output_dir.mkdir(exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                safe_headline = "".join(
                    c for c in headline[:30] if c.isalnum() or c in (" ", "-", "_")
                ).rstrip()
                safe_headline = safe_headline.replace(" ", "_")
                output_path = str(
                    output_dir / f"headline_image_{safe_headline}_{timestamp}.png"
                )

            # Use Playwright to capture screenshot
            async with async_playwright() as p:
                browser = await p.chromium.launch()

                # Set viewport and scale factor for high-DPI screenshots.
                # This lays out the page for a 600x600 screen but renders it
                # at 3x the resolution (1800x1800).
                page = await browser.new_page(
                    viewport={"width": render_width, "height": render_height},
                    device_scale_factor=output_scale_factor,
                )

                # Navigate to the local HTML file.
                # Using an absolute path is more reliable.
                await page.goto(f"file://{os.path.abspath(temp_html_path)}")

                # Wait for fonts to load
                await page.wait_for_timeout(2000)

                # Take screenshot of the page at the scaled resolution
                await page.screenshot(
                    path=output_path,
                    type="png",
                )

                await browser.close()

            # Clean up temporary directory and all its contents
            shutil.rmtree(temp_dir)

            return ImageGenerationResult(success=True, image_path=output_path)

        except Exception as e:
            return ImageGenerationResult(success=False, error=str(e))


if __name__ == "__main__":
    import asyncio

    # Default values for quick local testing (no CLI args needed)
    default_headline = (
        "OpenAI releases **GPT-5**, which is good but probably not that great."
    )
    default_source = "openai.com"
    default_template_path = (
        "./templates/jontrokotha-light.html"  # Use env DEFAULT_TEMPLATE or fallback
    )
    default_width = 600
    default_height = 600
    default_scale = 3

    generator = HeadlineImageGenerator(template_path=default_template_path)

    async def _run_test() -> None:
        result = await generator.generate_image(
            headline=default_headline,
            date=datetime.now(),
            source_domain=default_source,
            render_width=default_width,
            render_height=default_height,
            output_scale_factor=default_scale,
        )

        if result.success:
            print(f"✅ Image generated at: {result.image_path}")
        else:
            print(f"❌ Image generation failed: {result.error}")

    asyncio.run(_run_test())
