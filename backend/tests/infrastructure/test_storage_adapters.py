import io
from datetime import datetime, timezone

import pytest

from src.domain.entities.note import Note, NoteKind
from src.infrastructure.api.lrclib_client import parse_lrc
from src.infrastructure.storage.local_media_storage import LocalMediaStorage
from src.infrastructure.storage.sqlite_note_repository import SqliteNoteRepository

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20


class TestSqliteNotes:
    def test_roundtrip_and_filter(self, tmp_path):
        repo = SqliteNoteRepository(tmp_path / "t.db")
        unlock = datetime(2031, 5, 1, tzinfo=timezone.utc)
        repo.add(Note(id="a", kind=NoteKind.OPEN_WHEN, title="Carta", body="hola",
                      unlock_at=unlock, attachment_ids=("f" * 32,)))
        repo.add(Note(id="b", kind=NoteKind.MOMENT, title="Momento", body=""))

        got = repo.get("a")
        assert got.title == "Carta"
        assert got.unlock_at == unlock
        assert got.attachment_ids == ("f" * 32,)
        assert [n.id for n in repo.list(NoteKind.MOMENT)] == ["b"]
        assert len(repo.list()) == 2

    def test_delete(self, tmp_path):
        repo = SqliteNoteRepository(tmp_path / "t.db")
        repo.add(Note(id="a", kind=NoteKind.MOMENT, title="t", body=""))
        assert repo.delete("a")
        assert not repo.delete("a")
        assert repo.get("a") is None

    def test_sql_injection_attempt_is_inert(self, tmp_path):
        repo = SqliteNoteRepository(tmp_path / "t.db")
        repo.add(Note(id="a", kind=NoteKind.MOMENT, title="t", body=""))
        assert repo.get("a' OR '1'='1") is None
        assert len(repo.list()) == 1


class TestLocalMedia:
    def test_save_read_delete(self, tmp_path):
        storage = LocalMediaStorage(tmp_path)
        asset = storage.save(PNG, "image/png")
        assert storage.read(asset.id) == (PNG, "image/png")
        assert storage.delete(asset.id)
        assert storage.read(asset.id) is None

    def test_path_traversal_ids_are_rejected(self, tmp_path):
        storage = LocalMediaStorage(tmp_path / "uploads")
        (tmp_path / "secret.png").write_bytes(PNG)
        assert storage.read("../secret") is None
        assert storage.delete("../secret") is False

    def test_rejects_unknown_content_type(self, tmp_path):
        with pytest.raises(ValueError):
            LocalMediaStorage(tmp_path).save(b"x", "text/html")


class TestLrcParser:
    def test_parses_and_sorts(self):
        lrc = "[00:12.50] segunda\n[00:01.00] primera\n[ar:Artista]\n"
        lines = parse_lrc(lrc)
        assert [l.text for l in lines] == ["primera", "segunda"]
        assert lines[1].timestamp_seconds == 12.5

    def test_multiple_timestamps_and_empty_lines(self):
        lines = parse_lrc("[00:10.00][01:10.00] estribillo\n[00:20.00]\n")
        assert [l.timestamp_seconds for l in lines] == [10.0, 70.0]


class TestImageSanitizer:
    def test_strips_exif(self):
        Image = pytest.importorskip("PIL.Image")
        from src.infrastructure.storage.image_sanitizer import sanitize_image

        img = Image.new("RGB", (8, 8), "red")
        exif = Image.Exif()
        exif[0x010F] = "CamaraSecreta"  # campo Make
        buf = io.BytesIO()
        img.save(buf, format="JPEG", exif=exif)
        assert Image.open(io.BytesIO(buf.getvalue())).getexif()

        clean, mime = sanitize_image(buf.getvalue(), "image/jpeg")
        assert mime == "image/jpeg"
        assert not Image.open(io.BytesIO(clean)).getexif()

    def test_rejects_corrupt_image(self):
        pytest.importorskip("PIL")
        from src.infrastructure.storage.image_sanitizer import sanitize_image
        with pytest.raises(ValueError):
            sanitize_image(b"\x89PNG\r\n\x1a\nbasura", "image/png")


def test_sqlite_state_roundtrip(tmp_path):
    from src.infrastructure.storage.state_stores import SqliteStateRepository
    repo = SqliteStateRepository(tmp_path / "s.db")
    assert repo.get("partner") is None
    repo.put("partner", {"name": "Ana"})
    repo.put("partner", {"name": "Ana María"})
    assert repo.get("partner") == {"name": "Ana María"}
    repo.delete("partner")
    assert repo.get("partner") is None


@pytest.mark.parametrize("raw", [
    "https://abc.supabase.co", "https://abc.supabase.co/", " https://abc.supabase.co/rest/v1/ ",
    '"https://abc.supabase.co/rest/v1"', "abc.supabase.co",
])
def test_supabase_url_is_normalized(raw):
    from src.infrastructure.storage.supabase_stores import project_url
    assert project_url(raw) == "https://abc.supabase.co"


@pytest.mark.parametrize("status,code,expected", [
    (401, "", "SUPABASE_SERVICE_KEY"),
    (403, "42501", "permiso"),
    (404, "PGRST205", "no encuentra la tabla"),
    (500, "XX000", "error 500"),
    (None, "", "SUPABASE_URL"),
])
def test_supabase_errors_are_explained(status, code, expected):
    import requests

    from src.infrastructure.storage.supabase_stores import explain_error
    response = None
    if status:
        response = requests.Response()
        response.status_code = status
        response._content = ('{"code": "%s"}' % code).encode()
    assert expected in explain_error(requests.HTTPError(response=response))


def test_sqlite_upgrades_an_old_database(tmp_path):
    import sqlite3
    old = sqlite3.connect(tmp_path / "old.db")
    old.execute("CREATE TABLE notes (id TEXT PRIMARY KEY, kind TEXT, title TEXT, body TEXT, "
                "author TEXT, song_id TEXT, song_start_seconds INTEGER, highlighted_line TEXT, "
                "unlock_at TEXT, attachment_ids TEXT, created_at TEXT)")
    old.commit()
    old.close()
    repo = SqliteNoteRepository(tmp_path / "old.db")
    repo.add(Note(id="a", kind=NoteKind.DEDICATION, title="t", body="", clip_seconds=20))
    assert repo.get("a").clip_seconds == 20
