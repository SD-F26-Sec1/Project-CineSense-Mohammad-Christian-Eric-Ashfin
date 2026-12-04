## How to Run CineSense

### Option 1 — Use the Live Application (Recommended)

CineSense is deployed on Streamlit Community Cloud and can be accessed directly through a web browser.

**Live application:** [Launch CineSense](https://project-cinesense-mohammad-christian-eric-ashfin-jzjctvqzdkbah.streamlit.app/)

No installation, GitHub account, or programming environment is required.

1. Open the live application.
2. Search for a movie and select the correct title.
3. Optionally select a genre and release-year range.
4. Enable streaming availability and select your country if desired.
5. Generate movie recommendations.
6. Add movies to your watchlist and optionally export it as a CSV file.

### Option 2 — Run Locally

#### Prerequisites

- Python
- Git
- Git LFS
- Internet connection
- TMDB API credentials (optional, for streaming availability)

#### Step 1 — Clone the repository

```bash
git lfs install
git clone https://github.com/SD-F26-Sec1/Project-CineSense-Mohammad-Christian-Eric-Ashfin.git
cd Project-CineSense-Mohammad-Christian-Eric-Ashfin
git lfs pull
