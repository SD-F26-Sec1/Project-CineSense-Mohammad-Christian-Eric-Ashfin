# CineSense Proof of Concept

**Live demo:** [Open CineSense](https://cinesensemovierecommender.streamlit.app/) — hosted from Mohammad’s personal CineSense repository.

CineSense is a small content-based movie recommender for the CIS 3296 initial project proposal. This repository only proves that the planned tools work together; it is not the finished semester project.

The program loads the included sample CSV with pandas, converts movie metadata into TF-IDF vectors with scikit-learn, and ranks similar movies with cosine similarity. A minimal Streamlit page demonstrates the planned interface.

## Installation

You need:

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

**Command-line recommender**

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

**Web interface**

```bash
python -m streamlit run app.py
```

Streamlit opens the page in your browser. Pick a movie from the dropdown to see five recommendations. Press **Ctrl + C** in the terminal to stop the server.

When you're done, run `deactivate` to leave the virtual environment.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `python3: command not found` (macOS/Linux) or `py` not recognized (Windows) | Python is not installed or not on your PATH. Install it as described under Requirements. |
| `ModuleNotFoundError: No module named 'pandas'` (or `sklearn`, `streamlit`) | The virtual environment is not active. Activate it, then run the command again. If it still fails, rerun `python -m pip install -r requirements.txt`. |
| `streamlit: command not found` | Use `python -m streamlit run app.py` with the environment active. |
| PowerShell: "running scripts is disabled on this system" | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer `Y`, then activate again. |
| `ValueError: Movie not found: ...` | The title isn't in the sample catalog. Check the spelling against the `title` column of `data/movies_sample.csv`. |
| `FileNotFoundError` for `requirements.txt` | Your terminal isn't in the project folder. `cd` into it and try again. |

## Files

- `poc_recommender.py` - core proof of concept
- `app.py` - minimal Streamlit interface
- `data/movies_sample.csv` - small demonstration catalog (30 movies)
- `requirements.txt` - required libraries

The included CSV is a hand-written demonstration sample. The proposed full project will use a larger TMDB-derived dataset.

Author: Mohammad Ahnaf Shahriar
