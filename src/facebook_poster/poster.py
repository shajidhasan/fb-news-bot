"""
Facebook Poster implementation using Graph API.
"""

import os
import requests
from pathlib import Path
from typing import Optional
from .models import PostResult, CommentResult
from dotenv import load_dotenv


class FacebookPoster:
    """
    Facebook page poster using Graph API.

    This class handles posting images to Facebook pages and adding comments to posts.
    Requires a Facebook access token with appropriate permissions.
    """

    def __init__(
        self,
        access_token: Optional[str] = None,
        page_id: Optional[str] = None,
    ):
        """
        Initialize the Facebook poster.

        Args:
            access_token: Facebook access token. If None, will get from environment.
            page_id: Facebook page ID. If None, will get from environment.
        """
        # Load environment variables
        load_dotenv()

        self.access_token = access_token or os.getenv("FACEBOOK_ACCESS_TOKEN")
        self.page_id = page_id or os.getenv("FACEBOOK_PAGE_ID")
        self.graph_api_base = "https://graph.facebook.com/v23.0"

        if not self.access_token:
            raise ValueError(
                "Facebook access token is required. Set FACEBOOK_ACCESS_TOKEN in .env file"
            )

        if not self.page_id:
            raise ValueError(
                "Facebook page ID is required. Set FACEBOOK_PAGE_ID in .env file"
            )

    def post_image(self, image_path: str, caption: str = "") -> PostResult:
        """
        Post an image to the Facebook page.

        Args:
            image_path: Path to the image file to post
            caption: Caption text for the post

        Returns:
            PostResult object with success status and post details
        """
        try:
            # Verify image file exists
            if not Path(image_path).exists():
                return PostResult(
                    success=False, error=f"Image file not found: {image_path}"
                )

            # Prepare the API endpoint
            url = f"{self.graph_api_base}/{self.page_id}/photos"

            # Prepare the request data
            data = {
                "access_token": self.access_token,
                "message": caption,
                "published": "true",
            }

            # Open and prepare the image file
            with open(image_path, "rb") as image_file:
                files = {"source": image_file}

                # Make the API request
                response = requests.post(url, data=data, files=files)

            # Handle the response
            if response.status_code == 200:
                result = response.json()
                return PostResult(
                    success=True,
                    post_id=result.get("post_id"),
                    message="Image posted successfully",
                )
            else:
                error_data = (
                    response.json()
                    if response.headers.get("content-type", "").startswith(
                        "application/json"
                    )
                    else {}
                )
                error_message = error_data.get("error", {}).get(
                    "message", f"HTTP {response.status_code}"
                )

                return PostResult(
                    success=False, error=f"Failed to post image: {error_message}"
                )

        except Exception as e:
            return PostResult(
                success=False, error=f"Exception occurred while posting image: {str(e)}"
            )

    def add_comment(self, post_id: str, comment_text: str) -> CommentResult:
        """
        Add a comment to a Facebook post.

        Args:
            post_id: ID of the post to comment on
            comment_text: Text content of the comment

        Returns:
            CommentResult object with success status and comment details
        """
        try:
            # Prepare the API endpoint
            url = f"{self.graph_api_base}/{post_id}/comments"

            # Prepare the request data
            data = {"access_token": self.access_token, "message": comment_text}

            # Make the API request
            response = requests.post(url, data=data)

            # Handle the response
            if response.status_code == 200:
                result = response.json()
                return CommentResult(
                    success=True,
                    comment_id=result.get("id"),
                    message="Comment added successfully",
                )
            else:
                error_data = (
                    response.json()
                    if response.headers.get("content-type", "").startswith(
                        "application/json"
                    )
                    else {}
                )
                error_message = error_data.get("error", {}).get(
                    "message", f"HTTP {response.status_code}"
                )

                return CommentResult(
                    success=False, error=f"Failed to add comment: {error_message}"
                )

        except Exception as e:
            return CommentResult(
                success=False,
                error=f"Exception occurred while adding comment: {str(e)}",
            )
