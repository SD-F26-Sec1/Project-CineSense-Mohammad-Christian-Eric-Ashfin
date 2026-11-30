"""Poster presentation helpers; poster metadata never affects ranking."""

from pathlib import Path
from functools import lru_cache
import json
import re

PLACEHOLDER = Path(__file__).parent / "assets" / "poster-placeholder.svg"
REVIEW_FILE = Path(__file__).parent / "data" / "reviewed_posters.json"
IMAGE_PREFIX = "https://image.tmdb.org/t/p/w185"


@lru_cache(maxsize=1)
def reviewed_poster_paths():
    """Allow only exact reviewed images; a missing review file hides all posters."""
    try:
        data = json.loads(REVIEW_FILE.read_text(encoding="utf-8-sig"))
        if data.get("policy") != "reviewed-poster-images-v1":
            return frozenset()
        return frozenset(
            row["poster_path"] for row in data["posters"]
            if isinstance(row, dict) and isinstance(row.get("poster_path"), str)
            and re.fullmatch(r"/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)", row["poster_path"])
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return frozenset()


def is_reviewed_poster_url(url):
    return isinstance(url, str) and url.startswith(IMAGE_PREFIX) and url[len(IMAGE_PREFIX):] in reviewed_poster_paths()


def poster_source(path: str, reviewed_only=False) -> str:
    """Accept TMDB image paths only, falling back for missing/invalid metadata."""
    if isinstance(path, str) and re.fullmatch(r"/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)", path.strip()):
        if not reviewed_only or path.strip() in reviewed_poster_paths():
            return IMAGE_PREFIX + path.strip()
    return str(PLACEHOLDER)
