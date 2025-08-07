"""
Data models for Facebook posting functionality.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class PostResult:
    """Result of a Facebook post operation."""

    success: bool
    post_id: Optional[str] = None
    error: Optional[str] = None
    message: Optional[str] = None


@dataclass
class CommentResult:
    """Result of a Facebook comment operation."""

    success: bool
    comment_id: Optional[str] = None
    error: Optional[str] = None
    message: Optional[str] = None
