
"""CineSense movie recommendation interface."""

import streamlit as st
from poc_recommender import load_movies, recommend

st.set_page_config(page_title="CineSense", page_icon="🎬")

st.title("CineSense")
st.write("Choose a movie to get content-based recommendations.")

# Load movies safely
try:
    movies = load_movies()
except (FileNotFoundError, OSError):
    st.error("Movie data could not be loaded.")
    st.info("Please check that the movie dataset exists.")
    st.stop()
except (ValueError, KeyError):
    st.error("The movie dataset has an invalid format.")
    st.info("Please check the required movie columns.")
    st.stop()

# Validate catalog
if movies.empty:
    st.warning("No movies are currently available.")
    st.info("Please load a movie catalog and try again.")
    st.stop()

if "title" not in movies.columns:
    st.error("The movie catalog is missing movie titles.")
    st.stop()

titles = movies["title"].dropna().astype(str).tolist()

if not titles:
    st.warning("No valid movie titles are available.")
    st.stop()

# Accessible movie selection
title = st.selectbox(
    "Choose a movie",
    options=titles,
    index=None,
    placeholder="Select a movie...",
    help="Use your keyboard to navigate the movie list.",
)

if title is None:
    st.info("Select a movie above to see recommendations.")
    st.stop()

# Generate recommendations safely
try:
    recommendations = recommend(title)
except (ValueError, KeyError, IndexError):
    st.error("We couldn't find recommendations for this movie.")
    st.info("Try selecting a different movie.")
    st.stop()
except (FileNotFoundError, OSError):
    st.error("The recommendation data is unavailable.")
    st.info("Please check the dataset and try again.")
    st.stop()

if recommendations.empty:
    st.warning("No recommendations were found.")
    if st.button("Reset selection"):
        st.rerun()
    st.stop()

st.subheader("Recommended Movies")

for _, movie in recommendations.iterrows():
    movie_title = str(movie.get("title", "Unknown title"))
    year = movie.get("year", "Unknown")
    similarity = movie.get("similarity", 0)
    genres = str(movie.get("genres", "")).replace("|", ", ")

    st.write(
        f"**{movie_title} ({year})** — "
        f"Similarity: {similarity:.3f} — "
        f"Genres: {genres}"
    )
