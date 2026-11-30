# CineSense Proof of Concept

**Live demo:** [Open CineSense](https://project-cinesense-mohammad-christian-eric-ashfin-jzjctvqzdkbah.streamlit.app/) — deployed from the course repository. Open it in a browser; no IDE is required.

CineSense is a content-based movie recommender for the CIS 3296 course project. The application uses the full Kaggle TMDB catalog.

The program loads 1,537,332 movies from the Kaggle TMDB snapshot and ranks similar movies with cosine similarity. Genres, keywords and plot overviews are converted to TF-IDF vectors during an offline build. App startup loads those saved vectors and movie metadata instead of fitting the full catalog again. The compressed catalog, vectors and metadata are stored with Git LFS.

## Installation

You need:

- Python 3.10 or newer (developed with CPython 3.13.5)
- Windows 10/11, macOS, or Linux
- Internet access to clone the Git LFS catalog and install dependencies. Movie recommendations need no API key.

Check your Python version first:

| OS | Command |
| --- | --- |
| Windows | `py --version` |
| macOS / Linux | `python3 --version` |

If Python is missing, install it from [python.org](https://www.python.org/downloads/). On macOS you can also use Homebrew: `brew install python`.

## Build (one time)

CineSense is plain Python, so there is no compile step. "Building" means creating a virtual environment and installing the libraries.

Open a terminal **in the project folder** (the folder that contains `requirements.txt`).

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

When the environment is active, your prompt starts with `(.venv)`. The first install can take a few minutes.

## Download the catalog and saved index

Install [Git LFS](https://git-lfs.com/), then run these commands in the cloned repository:

```bash
git lfs install
git lfs pull
```

The application uses `data/movies_tmdb_kaggle.csv.gz`, approximately 212 MB compressed. This snapshot contains 1,537,332 movies, including optional TMDB poster paths. Cast and director are unavailable in this source and remain blank. Some records have incomplete metadata.

To refresh it manually, download the ZIP from [TMDB Movies on Kaggle](https://www.kaggle.com/datasets/asaniczka/tmdb-movies-dataset-2023-930k-movies) and run:

```bash
python scripts/import_kaggle_catalog.py path/to/tmdb-movies-dataset.zip
```

After replacing the catalog, rebuild its index before restarting or deploying:

```bash
python scripts/build_recommendation_index.py
```

This one-time command can take several minutes and substantial memory on a developer machine. It writes `data/tmdb_vectors.npz`, `data/tmdb_catalog.feather.gz` and `data/tmdb_vectors.json`. Commit all three together with any catalog changes. The metadata retains poster paths from the current catalog.

The app checks catalog, metadata, vector checksums and preprocessing configuration. If the saved files are missing or outdated, it reports a catalog error instead of silently fitting 1.5 million movies on the hosting server. A normal search or server restart does not retrain TF-IDF. Restarting still reloads saved files; extracted arrays and metadata are mapped from disk to limit RAM use. Rebuild after changing the dataset or TF-IDF preprocessing, then restart the app. Small explicit test catalogs are still fitted locally.

## Host on Streamlit Community Cloud

Connect the course repository and deploy branch `main` with entry point `app.py` after merging the hosting changes. Streamlit Community Cloud supports Git LFS. The deployment must download the catalog and both saved binary artifacts. Its page should report **1,537,332 movies (Kaggle TMDB)**. The initial download and extraction can take time, but it does not fit TF-IDF.

Test the merged deployment by searching for The Matrix, selecting the 1999 movie and requesting recommendations. The saved-index tests verify matching rankings, retained posters and no fitting on a fresh load. See [dataset provenance](docs/data_source.md).

### Movie posters and deployment copies

The Movie title field shows live search suggestions with small poster thumbnails. Choose a title to keep it highlighted in red; editing the search clears that selection. Posters also appear in recommendation details. Missing poster paths use a movie icon or placeholder. Posters load from TMDB's image CDN without an API key and do not affect similarity scores.

When copying this version to a separate deployment repository, include `app.py`, `movie_picker.py`, the entire `movie_picker_frontend/` folder, `movie_search.py`, `posters.py`, `assets/`, `poc_recommender.py`, `scripts/import_kaggle_catalog.py`, `requirements.txt`, and the updated LFS catalog. Prefer syncing the merged commit so the existing streaming-provider code and other files stay together. Run `git lfs pull` before copying the catalog and track it with Git LFS in the destination repository. Deploy `app.py` from the updated branch. No frontend build or Node.js installation is required.

Check the deployed app by searching for **The Matrix**, selecting **The Matrix (1999)**, and requesting recommendations. Verify thumbnails, the red selection highlight, and recommendation posters. If all movies show placeholders, confirm the deployed catalog has a `poster_path` column; copying only the UI files is insufficient.

## Run

Every time you open a new terminal, activate the environment again first (`source .venv/bin/activate` on macOS/Linux, `.\.venv\Scripts\Activate.ps1` on Windows).

**Command-line recommender**

```bash
python poc_recommender.py --movie-id tmdb:603
```

Select The Matrix by its stable ID, which distinguishes films sharing the same title:

```bash
python poc_recommender.py --movie-id tmdb:603
```

The title must match a movie in the active catalog exactly, ignoring capitalization (`"the matrix"` works, `"Matrix"` does not). Running the script with no title uses *The Matrix*. The web interface selects movies by stable movie ID, so films with the same title are distinct.

Optionally filter by any selected genre and an inclusive release-year range:

```bash
python poc_recommender.py --movie-id tmdb:603 --genre Action --genre "Science Fiction" --min-year 2000 --max-year 2020
```

Genre matching ignores capitalization. Repeat `--genre` to match any of the selected genres; omit it to include all genres. Filters apply before choosing the top five, using the same catalog similarity scores.

**Web interface**

```bash
python -m streamlit run app.py
```

Streamlit opens the page in your browser. It shows the active dataset and movie count. Type any part of a title and click a matching suggestion, optionally select genres and a release year range under **Filter recommendations**, then select **Get Recommendations**. Clear the genre selection to include all genres. Press **Ctrl + C** in the terminal to stop the server.

When you're done, run `deactivate` to leave the virtual environment.

## Where to watch

Enable **Show streaming availability (optional)** under **Where to watch settings**, choose a country, then request recommendations. CineSense displays subscription, free, ad-supported, rental, and purchase providers for your selected movie and its recommendations. The viewing-options button opens TMDB's watch page.

Availability comes from JustWatch through TMDB. Country listings are cached for one day and each movie's provider response for one hour. Check with the provider before paying, as listings can change.

Create an API credential in [TMDB account settings](https://www.themoviedb.org/settings/api). Save one of the following settings in `.streamlit/secrets.toml`:

```toml
TMDB_API_KEY = "your-api-key"
```

Alternatively, use `TMDB_ACCESS_TOKEN = "your-read-access-token"`. Environment variables with the same names are also supported. The secrets file is excluded from Git.

For Streamlit Community Cloud, open the **course app → Manage app → Settings → Secrets** and add the same TOML setting. Secrets belong to each app: deploying the course repo does not copy credentials from the personal app. The message “Add a TMDB API credential to enable streaming availability” means this course app has no credential configured. Use `.streamlit/secrets.toml.example` as a template for local setup; never commit the real secrets file or paste a credential into an issue or PR. Recommendations continue to work when availability is unconfigured or TMDB cannot be reached. API requests use existing TMDB movie IDs.

## Tests

### Poster safety (enabled by default)

The full movie catalog is searchable and recommendable, including R-rated movies
such as The Matrix. Poster safety is independent of movie certification, audience
ratings and TF-IDF ranking. Only exact image paths in `data/reviewed_posters.json`
are displayed in search thumbnails, selected previews and recommendations.
Unreviewed posters use a neutral placeholder while the movie remains available.
Old selected poster URLs are rechecked before rendering. Missing review data hides
images rather than allowing unreviewed images. The initial reviewed set contains
35 posters, including The Matrix series and Harry Potter series. Add an exact
poster path only after reviewing that image for nudity or sexual activity.
This is a conservative reviewed-image list, not an automatic nudity classifier.
An owner can explicitly disable image restrictions with the server environment
variable `POSTER_SAFETY_MODE=false`; no public UI toggle disables them.

### Optional strict classroom catalog (off by default)

If an owner explicitly sets `CLASSROOM_MODE=true`, the browser app searches and recommends only a limited list
of TMDB-checked, non-adult movies with known US **G, PG or PG-13** certifications.
R, NC-17, unrated, inconsistent and unverified titles are excluded. The app shows
the size of this classroom subset instead of presenting it as the full catalog.
All external posters are replaced with neutral placeholders, including search
thumbnails. Existing results, picker selections and watchlist entries are checked
before display. Missing policy data blocks browsing rather than exposing the full
catalog. TF-IDF ranks only permitted candidates before selecting the top results.

This is a conservative demo restriction, not a guarantee that every scene or
description is suitable for every audience. PG-13 titles can contain mature themes.
The original dataset and saved vectors are retained. Regenerate the checked list
with `python scripts/build_classroom_catalog.py` (requires the TMDB credential).
The bundled list checks 500 catalog candidates; it is not a certification of the
entire 1.5-million-movie dataset. An app owner can deliberately disable this mode
by setting the server environment variable `CLASSROOM_MODE=false`. No public UI
control exposes the unrestricted catalog during the classroom demo.

### IMDb ratings through OMDb

Recommendations also show **IMDb ratings (via OMDb)** and IMDb vote counts.
Add `OMDB_API_KEY = "your-omdb-api-key"` to the same local or hosted Secrets as
the existing TMDB credential. Never commit the real key. We use each TMDB movie's
`imdb_id` to request the exact movie from OMDb, rather than guessing by title.
The two rating sources share a cached TMDB details request. OMDb responses are
cached for one day and requested only for the displayed recommendations. The
free OMDb quota is shared by everyone using the app. Missing IDs, absent ratings,
network errors or an exhausted quota leave the recommendations usable, with an
unavailable label in place of the IMDb score. OMDb is independent of IMDb.
No catalog or TF-IDF rebuild is required.

### TMDB ratings

Each recommendation shows its **TMDB audience rating out of 10** and vote count.
These are TMDB scores, not IMDb scores or TF-IDF similarity scores. Ratings use
the existing `TMDB_API_KEY` or `TMDB_ACCESS_TOKEN` in the app's Secrets, even when
streaming lookups are switched off. Only the displayed movies are requested,
with responses cached for one hour. Missing votes display **Not rated**;
unconfigured credentials or API failures display **Unavailable** or
**Temporarily unavailable** while recommendations remain usable. No catalog or
TF-IDF rebuild is needed. Source: [TMDB movie details](https://developer.themoviedb.org/reference/movie-details).

With pytest installed, run the test suite:

```bash
python -m pytest -q
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python3: command not found` (macOS/Linux) or `py` not recognized (Windows) | Python is not installed or not on your PATH. Install it as described under Requirements. |
| `ModuleNotFoundError: No module named 'pandas'` (or `sklearn`, `streamlit`) | The virtual environment is not active. Activate it, then run the command again. If it still fails, rerun `python -m pip install -r requirements.txt`. |
| `streamlit: command not found` | Use `python -m streamlit run app.py` with the environment active. |
| PowerShell: "running scripts is disabled on this system" | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer `Y`, then activate again. |
| `ValueError: Movie not found: ...` | The title isn't in the active catalog. Search by title in the app or select a known movie ID. |
| Catalog error about a missing or outdated prepared index | Run `git lfs pull`. If the catalog or preprocessing changed, run `python scripts/build_recommendation_index.py`, commit the generated artifacts and restart. |
| Streaming credential message | Configure the TMDB credential in this app's Secrets, or disable the optional availability checkbox. Recommendations need no credential. |
| `FileNotFoundError` for `requirements.txt` | Your terminal isn't in the project folder. `cd` into it and try again. |

## Files

- `poc_recommender.py` - core proof of concept
- `app.py` - minimal Streamlit interface
- `data/movies_tmdb_kaggle.csv.gz` - full movie catalog tracked by Git LFS
- `scripts/import_kaggle_catalog.py` - converts the Kaggle archive to the application catalog
- `scripts/build_recommendation_index.py` - prepares vectors and metadata before deployment
- `data/tmdb_vectors.npz` and `data/tmdb_catalog.feather.gz` - saved index and metadata tracked by Git LFS
- `data/tmdb_vectors.json` - data checksums and preprocessing configuration
- `test_prepared_index.py` - verifies saved-index loading and stale-data recovery
- `docs/data_source.md` - source, attribution, and data limitations
- `requirements.txt` - required libraries

## Performance Optimization — Caching and Compression

Implemented persistent disk caching using Joblib to store the processed movie catalog and TF-IDF vectors across application restarts.

### Benchmark Results

| Metric | Before | After |
|---|---|---|
| Loading time | 63.169 s | 18.859 s |
| Repeated request | 0.4799 s | 0.4766 s |
| Catalog size | 1,537,332 | 1,537,332 |

### Improvements

- Reduced cached startup time by 70.15%.
- Achieved a 3.35x startup speedup.
- Added compressed persistent disk caching.
- Added cache invalidation and error recovery logic.
- Preserved existing recommendation functionality.
- Passed all 86 existing automated tests.

### Tradeoffs

First-time cache creation takes 84.070 seconds and requires approximately 490 MiB of local storage. Subsequent startups reuse the generated cache.

### Running the Benchmark

`python measure_timing.py`

Author: 
Mohammad Ahnaf Shahriar
Eric Benard Hudson
Ashfin Rahman
Christian Koch

