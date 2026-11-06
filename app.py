"""Small Streamlit screen proving the planned web framework works."""

import streamlit as st

from poc_recommender import DATA_FILE, load_movies, recommend


st.set_page_config(page_title="CineSense", page_icon="🎬")
st.title("CineSense")
st.write("Choose a movie to see five content-based recommendations.")

movies = load_movies()
st.caption(f"Catalog: {len(movies):,} movies ({'TMDB 5000' if DATA_FILE.name == 'movies_tmdb.csv' else 'sample'}).")
if DATA_FILE.name == "movies_tmdb.csv":
    st.caption("Data from [TMDB](https://www.themoviedb.org/). This product uses the TMDB API but is not endorsed or certified by TMDB.")
labels = {
    row.movie_id: f"{row.title} ({row.year or 'year unknown'})"
    for row in movies.itertuples()
}
movie_id = st.selectbox("Movie", movies["movie_id"].tolist(), format_func=labels.get)

for _, movie in recommend(movie_id=movie_id).iterrows():
    st.write(
        f"**{movie['title']} ({movie['year']})**  "
        f"Similarity: {movie['similarity']:.3f}  "
        f"Genres: {movie['genres'].replace('|', ', ')}"
    )
