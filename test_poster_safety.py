"""Image restrictions preserve the full catalog and original recommendations."""

from pathlib import Path
from types import SimpleNamespace

import pandas as pd

import posters
import movie_picker


def test_exact_reviewed_image_is_shown_and_unknown_image_hidden():
    import json
    approved = json.loads(posters.REVIEW_FILE.read_text(encoding="utf-8-sig"))['posters']
    matrix = next(row for row in approved if row['movie_id'] == 'tmdb:603')
    assert posters.poster_source(matrix['poster_path'], reviewed_only=True).startswith('https://image.tmdb.org/')
    assert posters.poster_source('/unreviewed.jpg', reviewed_only=True) == str(posters.PLACEHOLDER)
    assert not posters.is_reviewed_poster_url('https://other.example/unreviewed.jpg')


def test_missing_review_file_fails_closed(monkeypatch, tmp_path):
    posters.reviewed_poster_paths.cache_clear()
    with monkeypatch.context() as patch:
        patch.setattr(posters, 'REVIEW_FILE', tmp_path/'missing.json')
        assert posters.poster_source('/anything.jpg', reviewed_only=True) == str(posters.PLACEHOLDER)
    posters.reviewed_poster_paths.cache_clear()


def test_search_keeps_unreviewed_movies_but_removes_their_images():
    rows = pd.DataFrame([{'movie_id':'tmdb:1','title':'Example','year':'2000','poster_path':'/unreviewed.jpg'}])
    options = movie_picker.picker_options('Example', rows, reviewed_only=True)
    assert options == [{'id':'tmdb:1','label':'Example (2000)','poster':''}]


def test_old_selected_poster_is_sanitized_before_frontend_render(monkeypatch):
    state = {'poster_picker_state': {'query':'Example', 'selected':{'id':'tmdb:1',
        'label':'Example (2000)','poster':'https://image.tmdb.org/t/p/w185/unreviewed.jpg'}, 'event':None}}
    captured = {}
    monkeypatch.setattr(movie_picker, 'st', SimpleNamespace(session_state=state))
    def component(**kwargs):
        captured.update(kwargs)
        return None
    monkeypatch.setattr(movie_picker, '_component', component)
    rows=pd.DataFrame([{'movie_id':'tmdb:1','title':'Example','year':'2000','poster_path':'/unreviewed.jpg'}])
    assert movie_picker.movie_picker(rows, reviewed_only=True) == 'tmdb:1'
    assert captured['selected']['poster'] == ''
    assert captured['options'][0]['poster'] == ''


def test_default_ui_restores_matrix_and_keeps_full_search_catalog(monkeypatch):
    from streamlit.testing.v1 import AppTest
    import movie_ratings
    import imdb_ratings
    import poc_recommender as core
    count = len(core.load_movies())
    monkeypatch.delenv('CLASSROOM_MODE', raising=False)
    monkeypatch.delenv('POSTER_SAFETY_MODE', raising=False)
    def picker(movies, show_posters=True, reviewed_only=False):
        assert len(movies) == count
        assert 'tmdb:603' in set(movies.movie_id)
        assert show_posters and reviewed_only
        return 'tmdb:603'
    monkeypatch.setattr(movie_picker,'movie_picker',picker)
    for module,name in [(movie_ratings,'rating_labels'),(imdb_ratings,'imdb_rating_labels')]:
        monkeypatch.setattr(module,name,lambda ids,*args:dict.fromkeys(ids,'Unavailable'))
    app=AppTest.from_file(str(Path(__file__).with_name('app.py'))).run()
    next(button for button in app.button if button.label=='Get Recommendations').click().run()
    assert not app.exception
    actual=app.session_state['last_results']['results']
    assert actual.to_dict('records') == core.recommend(movie_id='tmdb:603').to_dict('records')
    assert 'Poster safety is on' in '\n'.join(item.value for item in app.caption)
