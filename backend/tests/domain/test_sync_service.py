"""
Tests para LyricsSyncService.
"""
import pytest
from src.domain.services.lyrics_sync_service import LyricsSyncService
from src.domain.entities.song import Lyrics, LyricLine
from src.domain.entities.player_state import PlayerState, PlayerStatus


class TestLyricsSyncService:
    def setup_method(self):
        self.service = LyricsSyncService()
        self.lyrics = Lyrics(
            song_id="test",
            lines=[
                LyricLine(timestamp_seconds=0, text="First line"),
                LyricLine(timestamp_seconds=5, text="Second line"),
                LyricLine(timestamp_seconds=10, text="Third line"),
            ]
        )

    def test_get_current_and_next(self):
        state = PlayerState(
            status=PlayerStatus.PLAYING,
            current_time_ms=6000,
            total_duration_ms=30000
        )

        current, next_line = self.service.get_current_and_next(self.lyrics, state)

        assert current.text == "Second line"
        assert next_line.text == "Third line"

    def test_estimate_synced_lyrics(self):
        plain = "Line 1\nLine 2\nLine 3\nLine 4"
        lyrics = self.service.estimate_synced_lyrics(plain, duration_seconds=20)

        assert len(lyrics.lines) == 4
        assert lyrics.lines[0].timestamp_seconds == 0.0
        assert lyrics.lines[1].timestamp_seconds == 5.0
        assert lyrics.lines[3].timestamp_seconds == 15.0