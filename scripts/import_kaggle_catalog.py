"""Convert the Kaggle TMDB archive into the CineSense catalog format."""

import argparse
import csv
import gzip
import io
from pathlib import Path
import zipfile


OUTPUT = Path(__file__).resolve().parents[1] / "data" / "movies_tmdb_kaggle.csv.gz"
FIELDS = ("movie_id", "title", "year", "genres", "keywords", "cast", "director", "overview")


def import_catalog(archive: Path) -> int:
    seen_ids = set()
    temporary = OUTPUT.with_suffix(".tmp")
    try:
        with zipfile.ZipFile(archive) as source:
            csv_files = [name for name in source.namelist() if name.lower().endswith(".csv")]
            if len(csv_files) != 1:
                raise ValueError("Expected a Kaggle archive containing one CSV.")
            with source.open(csv_files[0]) as raw, gzip.open(
                temporary, "wt", encoding="utf-8", newline="", compresslevel=3
            ) as target:
                rows = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
                required = {"id", "title", "release_date", "genres", "keywords", "overview"}
                if not required.issubset(rows.fieldnames or ()):
                    raise ValueError("The Kaggle CSV is missing required movie metadata.")
                writer = csv.writer(target)
                writer.writerow(FIELDS)
                for row in rows:
                    movie_id = (row["id"] or "").strip()
                    title = (row["title"] or "").strip()
                    if not movie_id.isdecimal() or not title or movie_id in seen_ids:
                        continue
                    seen_ids.add(movie_id)
                    year = (row["release_date"] or "")[:4]
                    writer.writerow((
                        f"tmdb:{movie_id}",
                        title,
                        year if year.isdecimal() else "",
                        (row["genres"] or "").replace(", ", "|"),
                        (row["keywords"] or "").replace(", ", "|"),
                        "",
                        "",
                        row["overview"] or "",
                    ))
        if not seen_ids:
            raise ValueError("The Kaggle CSV contains no usable movies.")
        temporary.replace(OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)
    return len(seen_ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Downloaded Kaggle dataset ZIP")
    count = import_catalog(parser.parse_args().archive)
    print(f"Imported {count:,} movies into {OUTPUT}")
