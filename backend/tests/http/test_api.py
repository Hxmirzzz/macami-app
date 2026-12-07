from typing import List, Optional

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from src.application.use_cases.manage_notes import ManageNotesUseCase  # noqa: E402
from src.domain.entities.song import LyricLine, Lyrics, Song  # noqa: E402
from src.domain.repositories.lyric_repository import LyricRepository  # noqa: E402
from src.domain.repositories.song_repository import SongRepository  # noqa: E402
from src.infrastructure.config.storage_config import StorageConfig  # noqa: E402
from src.infrastructure.storage.local_media_storage import LocalMediaStorage  # noqa: E402
from src.infrastructure.storage.sqlite_note_repository import SqliteNoteRepository  # noqa: E402
from src.interface_adapters.http.app import create_app, download_preview  # noqa: E402

TOKEN = "token-de-prueba"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
SONG = Song(id="1", title="Cancion Demo", artist="Artista Demo", album="Album",
            duration_seconds=180, preview_url="http://example.com/p.mp3")


class FakeSongs(SongRepository):
    def search(self, query: str, limit: int = 10) -> List[Song]:
        return [SONG]

    def get_by_id(self, song_id: str) -> Optional[Song]:
        return SONG if song_id == "1" else None

    def get_chart(self, genre: str = "all", limit: int = 10) -> List[Song]:
        return [SONG]


class FakeLyrics(LyricRepository):
    def get_lyrics(self, artist: str, title: str) -> Optional[Lyrics]:
        return Lyrics(song_id="1", source="fake", lines=[
            LyricLine(0.0, "uno"), LyricLine(0.0, "dos"), LyricLine(0.0, "tres")])

    def search_by_lyric(self, lyric_snippet: str) -> list:
        return []


def make_client(tmp_path, token: str = TOKEN) -> TestClient:
    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    config = StorageConfig(api_token=token)
    return TestClient(create_app(FakeSongs(), FakeLyrics(), uc, config))


def test_public_song_endpoints(tmp_path):
    c = make_client(tmp_path)
    assert c.get("/api/health").json() == {"status": "ok"}
    assert c.get("/api/songs/search", params={"q": "demo"}).json()[0]["id"] == "1"
    assert c.get("/api/songs/999").status_code == 404


def test_lyrics_estimate_distributes_over_preview(tmp_path):
    c = make_client(tmp_path)
    plain = c.get("/api/songs/1/lyrics").json()
    assert plain["synced"] is False
    est = c.get("/api/songs/1/lyrics", params={"estimate": True,
                                               "preview_seconds": 30}).json()
    assert est["synced"] is True
    assert [l["t"] for l in est["lines"]] == [0.0, 10.0, 20.0]


def test_private_endpoints_require_token(tmp_path):
    c = make_client(tmp_path)
    assert c.get("/api/notes").status_code == 401
    assert c.get("/api/notes", headers={"Authorization": "Bearer mal"}).status_code == 401
    assert c.get("/api/notes", headers=AUTH).status_code == 200


def test_private_api_disabled_without_configured_token(tmp_path):
    c = make_client(tmp_path, token="")
    assert c.get("/api/notes", headers=AUTH).status_code == 503


def test_note_lifecycle_and_locked_letter(tmp_path):
    c = make_client(tmp_path)
    ok = c.post("/api/notes", headers=AUTH, json={
        "kind": "dedication", "title": "Para ti", "body": "hola", "song_id": "1"})
    assert ok.status_code == 201
    assert ok.headers["cache-control"] == "no-store"

    locked = c.post("/api/notes", headers=AUTH, json={
        "kind": "open_when", "title": "Cuando me extrañes", "body": "secreto",
        "unlock_at": "2999-01-01T00:00:00Z"}).json()
    assert locked["locked"] is True and locked["body"] == "secreto"  # el autor ve lo que escribió

    listed = {n["id"]: n for n in c.get("/api/notes", headers=AUTH).json()}
    assert listed[locked["id"]]["locked"] is True
    assert listed[locked["id"]]["body"] == ""

    assert c.delete(f"/api/notes/{ok.json()['id']}", headers=AUTH).status_code == 204
    assert c.get(f"/api/notes/{ok.json()['id']}", headers=AUTH).status_code == 404


def test_invalid_note_is_rejected(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/notes", headers=AUTH, json={"kind": "dedication", "title": ""})
    assert r.status_code == 422


def test_media_upload_validates_content(tmp_path):
    c = make_client(tmp_path)
    bad = c.post("/api/media", headers=AUTH, content=b"<html>no soy imagen</html>")
    assert bad.status_code == 422

    good = c.post("/api/media", headers=AUTH, content=PNG)
    assert good.status_code == 201
    asset_id = good.json()["id"]
    got = c.get(f"/api/media/{asset_id}", headers=AUTH)
    assert got.status_code == 200 and got.content == PNG
    assert c.get(f"/api/media/{asset_id}").status_code == 401
    assert c.get("/api/media/..%2Fsecreto", headers=AUTH).status_code == 404


def test_deleting_note_removes_its_images(tmp_path):
    c = make_client(tmp_path)
    asset_id = c.post("/api/media", headers=AUTH, content=PNG).json()["id"]
    note = c.post("/api/notes", headers=AUTH, json={
        "kind": "moment", "title": "Foto", "attachment_ids": [asset_id]}).json()
    c.delete(f"/api/notes/{note['id']}", headers=AUTH)
    assert c.get(f"/api/media/{asset_id}", headers=AUTH).status_code == 404


def test_audio_proxy_and_event_date(tmp_path):
    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc,
                              StorageConfig(api_token=TOKEN),
                              fetch_audio=lambda url: b"ID3audio"))
    assert c.get("/api/songs/1/audio").content == b"ID3audio"
    assert c.get("/api/songs/2/audio").status_code == 404
    note = c.post("/api/notes", headers=AUTH, json={
        "kind": "moment", "title": "Dia", "event_date": "2025-02-14"}).json()
    assert c.get(f"/api/notes/{note['id']}", headers=AUTH).json()["event_date"] == "2025-02-14"


@pytest.mark.parametrize("url", ["http://cdn.dzcdn.net/a.mp3", "https://example.com/a.mp3",
                                 "https://dzcdn.net.example.com/a.mp3"])
def test_audio_download_rejects_foreign_hosts(url):
    with pytest.raises(ValueError):
        download_preview(url)
