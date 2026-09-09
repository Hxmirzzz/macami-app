"""
Adaptador: Cliente de MusicBrainz API (fallback para metadatos)
API gratuita, sin autenticación, datos abiertos.
Usado como respaldo si Deezer falla.
"""
import requests
import time
from typing import List, Optional
from src.domain.entities.song import Song
from src.domain.repositories.song_repository import SongRepository


class MusicBrainzClient(SongRepository):
    """Adaptador fallback usando MusicBrainz (sin auth, datos abiertos)."""

    BASE_URL = "https://musicbrainz.org/ws/2"
    RATE_LIMIT_DELAY = 1.0  # MusicBrainz requiere 1 req/segundo

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "LyricsPlayer/1.0 (contact@example.com)",
            "Accept": "application/json"
        })
        self._last_request_time = 0

    def _request(self, endpoint: str, params: dict = None) -> dict:
        elapsed = time.time() - self._last_request_time
        if elapsed < self.RATE_LIMIT_DELAY:
            time.sleep(self.RATE_LIMIT_DELAY - elapsed)

        url = f"{self.BASE_URL}/{endpoint}"
        response = self._session.get(url, params=params, timeout=10)
        self._last_request_time = time.time()

        response.raise_for_status()
        return response.json()

    def search(self, query: str, limit: int = 10) -> List[Song]:
        data = self._request("recording/", params={
            "query": query,
            "limit": min(limit, 25),
            "fmt": "json"
        })

        recordings = data.get("recordings", [])
        return [self._map_to_song(r) for r in recordings]

    def get_by_id(self, song_id: str) -> Optional[Song]:
        try:
            data = self._request(f"recording/{song_id}", params={"fmt": "json"})
            return self._map_to_song(data)
        except requests.RequestException:
            return None

    def get_chart(self, genre: str = "all", limit: int = 10) -> List[Song]:
        return []

    def _map_to_song(self, recording: dict) -> Song:
        artist_name = "Unknown Artist"
        artists = recording.get("artist-credit", [])
        if artists:
            artist_name = artists[0].get("name", "Unknown Artist")

        releases = recording.get("releases", [])
        album_name = releases[0].get("title", "Unknown Album") if releases else "Unknown Album"

        return Song(
            id=recording.get("id", ""),
            title=recording.get("title", "Unknown"),
            artist=artist_name,
            album=album_name,
            duration_seconds=self._parse_duration(recording.get("length", 0)),
            preview_url=None,
            cover_url=None,
            track_position=None
        )

    @staticmethod
    def _parse_duration(length_ms: int) -> int:
        return length_ms // 1000 if length_ms else 0