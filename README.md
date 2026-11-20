# CineSense Proof of Concept

**Live demo:** [Open CineSense](https://cinesensemovierecommender.streamlit.app/) — hosted from Mohammad’s personal CineSense repository. It will show the larger catalog only after that deployment is updated with this Sprint 1 code.

CineSense is a content-based movie recommender for the CIS 3296 course project. This Sprint 1 version includes a larger movie catalog but is not the finished semester project.

The program loads the included 25,000-movie Kaggle TMDB subset with pandas, converts genres, keywords, and plot overviews into TF-IDF vectors with scikit-learn, and ranks similar movies with cosine similarity. The TMDB 5000 catalog (including cast and director) and original 30-movie sample remain fallbacks.

## Installation

You need:

- Python 3.10 or newer (developed with CPython 3.13.5)
- Windows 10/11, macOS, or Linux
- Internet access to install dependencies and optionally download the Kaggle catalog. The included catalogs run without an API key or a separate dataset download.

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

## Use the larger Kaggle catalog

Download the ZIP from [TMDB Movies on Kaggle](https://www.kaggle.com/datasets/asaniczka/tmdb-movies-dataset-2023-930k-movies). From the project folder, run:

```bash
python scripts/import_kaggle_catalog.py path/to/tmdb-movies-dataset.zip
```

Restart CineSense after importing. It automatically prefers the generated `data/movies_tmdb_kaggle.csv.gz`. Without it, the app uses the bundled hosted subset, then the TMDB 5000 CSV, then the original sample. The full generated file is local and excluded from Git. Repeat the same import to replace it with a newer download.

The Kaggle catalog uses genres, keywords, and plot overviews. It has no cast or director columns. The first recommendation in a process may take longer while CineSense builds the TF-IDF index. In the browser, type part of a title before selecting a match. For an unambiguous CLI example, run `python poc_recommender.py --movie-id tmdb:603`.

## Host on Streamlit Community Cloud

Open the **Movie title** picker to search and browse compact poster thumbnails beside movie names and years. Choosing a movie closes the menu and highlights the chosen title in red; reopening the menu highlights its row. Search results are capped at 100, so narrow the query to find other titles. There is no separate poster list. Recommendations also show posters. Poster paths come from the Kaggle snapshot and images load from TMDB over HTTPS; missing metadata uses a film icon in the picker and a neutral placeholder in recommendations. Posters require network access, but movie selection and ranking do not depend on images loading. Older catalogs without poster metadata remain supported. Reimport a local full Kaggle catalog to add poster paths if it was generated with an older importer. Streamlit 1.55 or newer is required for the picker to close automatically after selection.

Deploy `app.py` from the branch containing `data/movies_tmdb_kaggle_hosted.csv.gz`, with `requirements.txt` at the repository root. The bundled subset needs no Kaggle account, runtime download, API key, or Git LFS. Reboot an existing deployment after changing catalogs. Confirm the page reports **25,000 movies (Kaggle TMDB hosted subset)**.

The subset contains the 25,000 most-voted movies with nonblank genres and overviews, with numeric movie ID breaking vote-count ties. It is a fixed snapshot, not the complete Kaggle dataset or a daily feed. Rebuild it from a downloaded ZIP with:

```bash
python scripts/import_kaggle_catalog.py path/to/tmdb-movies-dataset.zip --max-movies 25000 --output data/movies_tmdb_kaggle_hosted.csv.gz
```

The committed subset, including poster paths, is approximately 5.1 MiB compressed. An initial Windows/Python 3.13.1 benchmark before poster metadata was added measured approximately 206 MiB peak process working set, 2.1 seconds for catalog loading plus the first filtered recommendation, and 0.061 seconds median for five repeated requests. These measurements cover the core recommender, not image rendering, hosted Streamlit overhead, or concurrent visitors; verify the deployment logs and responsiveness after publishing. See [dataset provenance](docs/data_source.md).

## Run

Every time you open a new terminal, activate the environment again first (`source .venv/bin/activate` on macOS/Linux, `.\.venv\Scripts\Activate.ps1` on Windows).

**Command-line recommender**

```bash
python poc_recommender.py "The Matrix"
```

Example output with the TMDB 5000 fallback catalog (the Kaggle subset produces different scores and results):

```
CineSense recommendations for The Matrix:

1. The Matrix Revolutions (2003) - Adventure|Action|Thriller|Science Fiction - score 0.494
2. The Matrix Reloaded (2003) - Adventure|Action|Thriller|Science Fiction - score 0.378
3. Jupiter Ascending (2015) - Science Fiction|Fantasy|Action|Adventure - score 0.216
4. Cloud Atlas (2012) - Drama|Science Fiction - score 0.203
5. Speed Racer (2008) - Action|Family|Science Fiction - score 0.177
```

The title must match a movie in the active catalog exactly, ignoring capitalization (`"the matrix"` works, `"Matrix"` does not). Running the script with no title uses *The Matrix*. The web interface selects movies by stable movie ID, so films with the same title are distinct.

Optionally filter by any selected genre and an inclusive release-year range:

```bash
python poc_recommender.py "The Matrix" --genre Action --genre "Science Fiction" --min-year 2000 --max-year 2020
```

Genre matching ignores capitalization. Repeat `--genre` to match any of the selected genres; omit it to include all genres. Filters apply before choosing the top five, using the same catalog similarity scores.

**Web interface**

```bash
python -m streamlit run app.py
```

Streamlit opens the page in your browser. It shows the active dataset and movie count. Pick a movie, optionally select genres and a release year range under **Filter recommendations**, then select **Get Recommendations**. Clear the genre selection to include all genres. Press **Ctrl + C** in the terminal to stop the server.

When you're done, run `deactivate` to leave the virtual environment.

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
| `ValueError: Movie not found: ...` | The title isn't in the active catalog. Check the spelling against the `title` column of `data/movies_tmdb.csv` (or the sample CSV if the larger file is absent). |
| `FileNotFoundError` for `requirements.txt` | Your terminal isn't in the project folder. `cd` into it and try again. |

## Files

- `poc_recommender.py` - core proof of concept
- `app.py` - minimal Streamlit interface
- `data/movies_tmdb.csv` - larger catalog with 4,803 movies and plot overviews
- `data/movies_tmdb_kaggle_hosted.csv.gz` - bundled 25,000-movie Kaggle subset for hosting
- `data/movies_sample.csv` - small demonstration catalog (30 movies)
- `scripts/build_tmdb_catalog.py` - reproducibly converts the source ZIP to the included catalog
- `docs/data_source.md` - source, attribution, and data limitations
- `requirements.txt` - required libraries

The included TMDB data is a historical snapshot, not a live API feed. See [data source notes](docs/data_source.md) before redistributing or expanding it.

Author: Mohammad Ahnaf Shahriar
