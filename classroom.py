"""Fail-closed classroom catalog policy, independent of audience scores."""

import json
from pathlib import Path
import re

ALLOWED_CERTIFICATIONS = {"G", "PG", "PG-13"}
CLASSROOM_FILE = Path(__file__).parent / "data" / "classroom_movies.json"


def acceptable_movie(details, release_dates):
    """Require a non-adult flag and known, consistently allowed US certificates."""
    if not isinstance(details, dict) or details.get("adult") is not False:
        return False
    if not isinstance(release_dates, dict) or not isinstance(release_dates.get("results"), list):
        return False
    certificates = set()
    for region in release_dates["results"]:
        if not isinstance(region, dict) or region.get("iso_3166_1") != "US":
            continue
        dates = region.get("release_dates")
        if not isinstance(dates, list):
            return False
        for item in dates:
            if not isinstance(item, dict) or not isinstance(item.get("certification"), str):
                return False
            if item["certification"].strip():
                certificates.add(item["certification"].strip())
    return bool(certificates) and certificates <= ALLOWED_CERTIFICATIONS


def classroom_ids(path=None):
    """An absent or invalid policy never falls back to the unrestricted catalog."""
    try:
        data = json.loads(Path(path or CLASSROOM_FILE).read_text(encoding="utf-8"))
        if data.get("policy") != "US-G-PG-PG13-no-external-posters-v1":
            return frozenset()
        return frozenset(
            row["movie_id"] for row in data["movies"]
            if isinstance(row, dict)
            and isinstance(row.get("movie_id"), str)
            and re.fullmatch(r"tmdb:[1-9]\d*", row["movie_id"])
            and row.get("adult") is False
            and isinstance(row.get("certifications"), list)
            and row["certifications"]
            and all(isinstance(cert, str) and cert in ALLOWED_CERTIFICATIONS
                    for cert in row["certifications"])
        )
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return frozenset()
