# CineSense

**Live demo:** [Open CineSense](https://cinesensemovierecommender.streamlit.app/) — hosted from Mohammad's personal CineSense repository.

CineSense is a content-based movie recommender built for CIS 3296 Software Design. It combines each movie's genres, keywords, cast, director, and plot overview into a text profile, converts profiles to [TF-IDF](https://en.wikipedia.org/wiki/Tf%E2%80%93idf) vectors, and ranks similar movies using [cosine similarity](https://en.wikipedia.org/wiki/Cosine_similarity).

A minimal Streamlit web interface and a command-line script let users select a movie and instantly see five similar films.

## Features

- **Content-based recommendations** — ranks movies by shared genres, keywords, cast, director, and plot text using TF-IDF and cosine similarity.
- **Release-year filtering** — narrow results to a specific year range.
- **Accessible web interface** — keyboard-navigable controls, meaningful labels and headings, expandable result details, and readable layout at 200 % zoom.
- **Clear error recovery** — friendly messages for missing data, unknown titles, empty results, and invalid filters instead of raw tracebacks.
- **Command-line interface** — get recommendations directly from the terminal.

## Requirements

- Python 3.10 or newer (developed with CPython 3.13.5)
- Windows 10/11, macOS, or Linux
- Internet access for the first `pip install` only. The sample data is included, so no API key or download is needed.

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

## Run

Every time you open a new terminal, activate the environment again first (`source .venv/bin/activate` on macOS/Linux, `.\.venv\Scripts\Activate.ps1` on Windows).

### Web interface

```bash
python -m streamlit run app.py
```

Streamlit opens the page in your browser. Pick a movie from the dropdown and press **Get Recommendations** to see five similar films. Each result is shown in an expandable card with genres and a similarity score. Use the optional year-filter section to narrow results by release year.

All controls — the movie selector, year filters, the recommendation button, and detail expanders — are reachable with **Tab** / **Shift+Tab** and operable with **Enter** or **Space**.

Press **Ctrl+C** in the terminal to stop the server.

### Command-line recommender

```bash
python poc_recommender.py "The Matrix"
```

Expected output:

```
CineSense recommendations for The Matrix:

1. John Wick (2014) - Action|Thriller|Crime - score 0.101
2. Mad Max Fury Road (2015) - Action|Adventure|Science Fiction - score 0.096
3. Ex Machina (2014) - Science Fiction|Drama|Thriller - score 0.091
4. Memento (2000) - Mystery|Thriller|Crime - score 0.086
5. Blade Runner 2049 (2017) - Science Fiction|Drama|Mystery - score 0.071
```

The title must match a movie in `data/movies_sample.csv` exactly, ignoring capitalization (`"the matrix"` works, `"Matrix"` does not). Running the script with no title uses *The Matrix*.

**Optional year filtering:**

```bash
python poc_recommender.py "Inception" --min-year 2010 --max-year 2020
```

### Running tests

```bash
python -m pytest test_error_recovery.py -v
```

When you're done, run `deactivate` to leave the virtual environment.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python3: command not found` (macOS/Linux) or `py` not recognized (Windows) | Python is not installed or not on your PATH. Install it as described under Requirements. |
| `ModuleNotFoundError: No module named 'pandas'` (or `sklearn`, `streamlit`) | The virtual environment is not active. Activate it, then run the command again. If it still fails, rerun `python -m pip install -r requirements.txt`. |
| `streamlit: command not found` | Use `python -m streamlit run app.py` with the environment active. |
| PowerShell: "running scripts is disabled on this system" | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer `Y`, then activate again. |
| `Movie not found: ...` | The title isn't in the sample catalog. Check the spelling against the `title` column of `data/movies_sample.csv`. |
| `FileNotFoundError` for `requirements.txt` | Your terminal isn't in the project folder. `cd` into it and try again. |
| `Unable to load the movie catalog` in the web app | The data file is missing or malformed. Make sure `data/movies_sample.csv` exists and contains the expected columns. |

## Files

| File | Purpose |
| --- | --- |
| `poc_recommender.py` | Core recommendation engine with error recovery |
| `app.py` | Accessible Streamlit web interface |
| `test_error_recovery.py` | Tests for error handling and normal operation |
| `data/movies_sample.csv` | Small demonstration catalog (30 movies) |
| `requirements.txt` | Required Python libraries |
| `docs/` | Project proposal, product vision, and feature backlog |

The included CSV is a hand-written demonstration sample. The proposed full project will use a larger TMDB-derived dataset.

## Team

- Mohammad Ahnaf Shahriar
- Christian
- Eric
- Ashfin Rahman
