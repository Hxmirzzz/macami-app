"""
Adaptador: Cliente de la API de Deezer
Implementa el puerto SongRepository usando la API pública de Deezer.
Principio OCP: Se puede reemplazar por Spotify, Apple Music, etc.
Principio DIP: Depende de la abstracción SongRepository.

Deezer API es gratuita y no requiere autenticación para datos públicos.
"""
import requests
import time
from typing import List, Optional
from src.domain.entities.song import Song
from src.domain.repositories.song_repository import SongRepository


class DeezerClient(SongRepository):
    """Adaptador para la API pública de Deezer."""

    BASE_URL = "https://api.deezer.com"
    RATE_LIMIT_DELAY = 0.2  # 5 req/segundo para respetar límites

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": "LyricsPlayer/1.0 (Educational Project)"
        })
        self._last_request_time = 0

    def _request(self, endpoint: str, params: dict = None) -> dict:
        """Realiza una petición respetando rate limits."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.RATE_LIMIT_DELAY:
            time.sleep(self.RATE_LIMIT_DELAY - elapsed)

        url = f"{self.BASE_URL}/{endpoint}"
        response = self._session.get(url, params=params, timeout=10)
        self._last_request_time = time.time()

        response.raise_for_status()
        return response.json()

    def search(self, query: str, limit: int = 10) -> List[Song]:
        data = self._request("search/track", params={
            "q": query,
            "limit": min(limit, 25),
            "order": "RANKING"
        })

        tracks = data.get("data", [])
        return [self._map_to_song(t) for t in tracks]

    def get_by_id(self, song_id: str) -> Optional[Song]:
        try:
            data = self._request(f"track/{song_id}")
            if "error" in data:
                return None
            return self._map_to_song(data)
        except requests.RequestException:
            return None

    def get_chart(self, genre: str = "all", limit: int = 10) -> List[Song]:
        data = self._request("chart/0/tracks", params={"limit": min(limit, 25)})
        tracks = data.get("data", [])
        return [self._map_to_song(t) for t in tracks]

    def _map_to_song(self, track_data: dict) -> Song:
        """Mapea respuesta de Deezer a entidad de dominio Song."""
        artist = track_data.get("artist", {})
        album = track_data.get("album", {})

        return Song(
            id=str(track_data.get("id", "")),
            title=track_data.get("title", "Unknown"),
            artist=artist.get("name", "Unknown Artist"),
            album=album.get("title", "Unknown Album"),
            duration_seconds=track_data.get("duration", 0),
            preview_url=track_data.get("preview"),
            cover_url=album.get("cover_big") or album.get("cover"),
            track_position=track_data.get("track_position")
        )