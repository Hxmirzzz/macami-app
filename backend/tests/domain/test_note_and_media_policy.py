from datetime import datetime, timedelta, timezone

import pytest

from src.domain.entities.note import Note, NoteKind
from src.domain.services.media_policy import MAX_IMAGE_BYTES, validate_image

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 20
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 20


class TestNote:
    def test_requires_title(self):
        with pytest.raises(ValueError):
            Note(id="1", kind=NoteKind.DEDICATION, title="  ", body="x")

    def test_rejects_negative_start(self):
        with pytest.raises(ValueError):
            Note(id="1", kind=NoteKind.DEDICATION, title="t", body="x",
                 song_start_seconds=-1)

    def test_locked_until_unlock_date(self):
        now = datetime(2030, 1, 1, tzinfo=timezone.utc)
        future = Note(id="1", kind=NoteKind.OPEN_WHEN, title="t", body="x",
                      unlock_at=now + timedelta(days=1))
        past = Note(id="2", kind=NoteKind.OPEN_WHEN, title="t", body="x",
                    unlock_at=now - timedelta(days=1))
        assert future.is_locked(now)
        assert not past.is_locked(now)

    def test_without_unlock_date_is_open(self):
        assert not Note(id="1", kind=NoteKind.MOMENT, title="t", body="x").is_locked()


class TestMediaPolicy:
    def test_detects_real_types(self):
        assert validate_image(PNG) == "image/png"
        assert validate_image(JPEG) == "image/jpeg"
        assert validate_image(WEBP) == "image/webp"

    def test_rejects_non_images(self):
        with pytest.raises(ValueError):
            validate_image(b"<script>alert(1)</script>")

    def test_rejects_empty_and_oversized(self):
        with pytest.raises(ValueError):
            validate_image(b"")
        with pytest.raises(ValueError):
            validate_image(PNG + b"\x00" * MAX_IMAGE_BYTES)
