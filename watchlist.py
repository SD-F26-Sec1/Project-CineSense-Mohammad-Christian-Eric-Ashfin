import csv
import io

def add_movie(watchlist: list, movie: dict) -> None:
    if not isinstance(movie, dict):
        raise ValueError("Movie must be a dictionary.")
    required_keys = {'title', 'year', 'genres', 'movie_id'}
    if not required_keys.issubset(movie.keys()):
        raise ValueError(f"Movie dictionary must contain the keys: {required_keys}")
    if 'movie_id' in movie and any(m.get('movie_id') == movie['movie_id'] for m in watchlist):
        return
    watchlist.append(dict(movie, note=""))

def remove_movie(watchlist: list, movie_id: str) -> None:
    for movie in watchlist:
        if movie.get('movie_id') == movie_id:
            watchlist.remove(movie)
            return

def to_csv(watchlist: list) -> str:
    """Return the watchlist as CSV text with columns: title, year, genres, note."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['title', 'year', 'genres', 'note'])
    for movie in watchlist:
        writer.writerow([movie['title'], movie['year'], movie['genres'], movie['note']])
    return output.getvalue()