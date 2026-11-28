# CineSense Proof of Concept

**Live demo:** [Open CineSense](https://cinesensemovierecommender.streamlit.app/) — hosted from Mohammad’s personal CineSense repository. It will show the larger catalog only after that deployment is updated with this Sprint 1 code.

CineSense is a content-based movie recommender for the CIS 3296 course project. The application uses the full Kaggle TMDB catalog.

The program loads 1,537,332 movies from the Kaggle TMDB snapshot, converts genres, keywords, and plot overviews into TF-IDF vectors, and ranks similar movies with cosine similarity. The full compressed catalog is stored with Git LFS.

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

## Download the catalog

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

Restart the app after replacing the catalog. The first request builds the TF-IDF index and requires more time and memory than subsequent requests. Updates require a new import and commit.

## Host on Streamlit Community Cloud

Connect the course repository and deploy branch `main` with entry point `app.py`. Streamlit Community Cloud supports Git LFS. Confirm that the deployment downloads the full catalog and that its page reports **1,537,332 movies (Kaggle TMDB)**.

The full catalog has been verified locally. Validate memory usage and startup in the hosted deployment before the class demo. See [dataset provenance](docs/data_source.md).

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

Choose a country under **Where to watch settings**, then request recommendations. CineSense displays subscription, free, ad-supported, rental, and purchase providers for your selected movie and its recommendations. The viewing-options button opens TMDB's watch page.

Availability comes from JustWatch through TMDB. Country listings are cached for one day and each movie's provider response for one hour. Check with the provider before paying, as listings can change.

Create an API credential in [TMDB account settings](https://www.themoviedb.org/settings/api). Save one of the following settings in `.streamlit/secrets.toml`:

```toml
TMDB_API_KEY = "your-api-key"
```

Alternatively, use `TMDB_ACCESS_TOKEN = "your-read-access-token"`. Environment variables with the same names are also supported. The secrets file is excluded from Git.

For Streamlit Community Cloud, add the credential through **App settings → Secrets**. Recommendations continue to work when availability is unconfigured or TMDB cannot be reached. API requests use existing TMDB movie IDs.

## Tests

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
| `FileNotFoundError` for `requirements.txt` | Your terminal isn't in the project folder. `cd` into it and try again. |

## Files

- `poc_recommender.py` - core proof of concept
- `app.py` - minimal Streamlit interface
- `data/movies_tmdb_kaggle.csv.gz` - full movie catalog tracked by Git LFS
- `scripts/import_kaggle_catalog.py` - converts the Kaggle archive to the application catalog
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

Author: Mohammad Ahnaf Shahriar
