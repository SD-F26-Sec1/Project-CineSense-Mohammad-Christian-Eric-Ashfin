"""Poster presentation helpers; poster metadata never affects ranking."""

from pathlib import Path
import re

PLACEHOLDER = Path(__file__).parent / "assets" / "poster-placeholder.svg"


def poster_source(path: str) -> str:
    """Accept TMDB image paths only, falling back for missing/invalid metadata."""
    if isinstance(path, str) and re.fullmatch(r"/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)", path.strip()):
        return "https://image.tmdb.org/t/p/w185" + path.strip()
    return str(PLACEHOLDER)
