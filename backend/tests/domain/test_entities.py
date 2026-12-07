"""
Tests para entidades de dominio.
"""
import pytest
from src.domain.entities.song import Song, LyricLine, Lyrics
from src.domain.entities.player_state import PlayerState, PlayerStatus


class TestSong:
    def test_create_song(self):
        song = Song(
            id="123",
            title="Test Song",
            artist="Test Artist",
            album="Test Album",
            duration_seconds=180,
            preview_url="http://example.com/preview.mp3"
        )
        assert song.id == "123"
        assert song.title == "Test Song"
        assert song.formatted_duration == "03:00"

    def test_song_requires_id(self):
        with pytest.raises(ValueError):
            Song(id="", title="Test", artist="Artist", album="Album", duration_seconds=0)


class TestLyrics:
    def test_get_line_at_timestamp(self):
        lyrics = Lyrics(
            song_id="123",
            lines=[
                LyricLine(timestamp_seconds=0, text="Line 1"),
                LyricLine(timestamp_seconds=5, text="Line 2"),
                LyricLine(timestamp_seconds=10, text="Line 3"),
            ]
        )

        assert lyrics.get_line_at(3).text == "Line 1"
        assert lyrics.get_line_at(7).text == "Line 2"
        assert lyrics.get_line_at(15).text == "Line 3"

    def test_get_next_line(self):
        lyrics = Lyrics(
            song_id="123",
            lines=[
                LyricLine(timestamp_seconds=0, text="Line 1"),
                LyricLine(timestamp_seconds=5, text="Line 2"),
            ]
        )

        assert lyrics.get_next_line(0).text == "Line 2"
        assert lyrics.get_next_line(5) is None


class TestPlayerState:
    def test_progress_calculation(self):
        state = PlayerState(
            status=PlayerStatus.PLAYING,
            current_time_ms=30000,
            total_duration_ms=120000
        )
        assert state.progress == 0.25

    def test_formatted_time(self):
        state = PlayerState(current_time_ms=125000)
        assert state.formatted_current_time() == "02:05"