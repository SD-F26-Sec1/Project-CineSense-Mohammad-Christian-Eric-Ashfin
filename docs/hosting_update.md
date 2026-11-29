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

The branch has been reviewed and merged into `main`. Hosted application startup and movie recommendations have been verified. Streaming provider availability requires separate validation of the deployment's TMDB configuration.

## Final Release and Deployment Update

CineSense v1.0.0 has been released and successfully launched on Streamlit Community Cloud.

### Final Validation
- All outstanding pull requests were merged.
- Merge conflicts and dependency issues were resolved.
- 98 automated tests and 4 subtests passed.
- The full catalog of 1,537,332 movies loaded successfully.
- Hosted movie search and recommendations were verified.
- Application access while signed out was verified.

### Performance Improvements

| Implementation | Initial Request |
|---|---:|
| Original implementation | 63.169 seconds |
| Persistent disk caching | 18.859 seconds |
| Combined prepared-index implementation | 2.313 seconds |

The combined team implementation reduced measured local initial request time by 96.34%.

### Final Release

Version: v1.0.0

Live application:
https://project-cinesense-mohammad-christian-eric-ashfin-jzjctvqzdkbah.streamlit.app/

GitHub release:
https://github.com/SD-F26-Sec1/Project-CineSense-Mohammad-Christian-Eric-Ashfin/releases/tag/v1.0.0