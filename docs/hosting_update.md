# Course hosting update

Mohammad Ahnaf Shahriar implemented this follow-up to the course hosting task.

The full catalog previously parsed the CSV and fitted TF-IDF again when a server
process started. The app now loads saved vectors and mapped movie metadata.
The offline build retains poster paths and records checksums and preprocessing
settings. Missing or stale files produce a rebuild message instead of triggering
a full training run on the hosting server.

The README now links to the course-repository Streamlit app and explains Git LFS,
rebuilding after dataset changes, and configuring TMDB secrets separately for each
deployment. No real API credential is included in the repository.

Validation on November 27, 2026:

- Full suite: 93 tests and 4 subtests passed.
- A fresh-process check loaded all 1,537,332 movies and returned five Matrix
  recommendations while CSV parsing and TF-IDF fitting were disabled.
- Streamlit integration checks cover startup, recommendations and adding a movie
  to the watchlist with the full saved catalog. The custom picker was supplied a
  fixed movie ID in this check; search and poster matching have separate tests.

The branch still requires review and merge before the `main` deployment receives
these changes. After merging, check a fresh hosted startup and configure the
course app's TMDB secret to enable the optional streaming lookup.
