"""Build a limited certified catalog for classroom demos using TMDB metadata."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import tomllib
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from classroom import acceptable_movie, CLASSROOM_FILE


def main():
    secret_path = ROOT / ".streamlit/secrets.toml"
    secrets = tomllib.loads(secret_path.read_text(encoding="utf-8-sig")) if secret_path.exists() else {}
    key = os.environ.get("TMDB_API_KEY") or secrets.get("TMDB_API_KEY", "")
    token = os.environ.get("TMDB_ACCESS_TOKEN") or secrets.get("TMDB_ACCESS_TOKEN", "")
    if not key and not token:
        raise SystemExit("Configure a TMDB credential before checking certifications.")
    movies = pd.read_csv(ROOT / "data/movies_tmdb_kaggle.csv.gz", nrows=500, keep_default_na=False)

    def check(row):
        movie_id = row.movie_id.split(":")[1]
        params = {"append_to_response": "release_dates"}
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + token
        else:
            params["api_key"] = key
        url = f"https://api.themoviedb.org/3/movie/{movie_id}?" + urlencode(params)
        try:
            with urlopen(Request(url, headers=headers), timeout=8) as response:
                details = json.load(response)
            if details.get("id") != int(movie_id) or not acceptable_movie(details, details.get("release_dates")):
                return None
            certificates = sorted({release["certification"].strip()
                for region in details["release_dates"]["results"] if region.get("iso_3166_1") == "US"
                for release in region["release_dates"] if release.get("certification", "").strip()})
            return {"movie_id": row.movie_id, "title": row.title,
                    "adult": False, "certifications": certificates}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        approved = [entry for entry in pool.map(check, movies.itertuples()) if entry]
    if not approved:
        raise SystemExit("No verified movies; existing policy file has not been replaced.")
    output = {"policy": "US-G-PG-PG13-no-external-posters-v1",
              "checked_at": datetime.now(timezone.utc).isoformat(),
              "source": "TMDB movie details and US release certifications",
              "candidate_count": len(movies), "movies": approved}
    CLASSROOM_FILE.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(f"Classroom catalog: {len(approved)} verified movies out of {len(movies)} candidates.")


if __name__ == "__main__":
    main()
