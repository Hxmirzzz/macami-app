"""
Adaptador: Cliente de lyrics.ovh API
Implementa el puerto LyricRepository.
API gratuita, sin autenticación, devuelve letras completas.

Nota: Las letras de lyrics.ovh no vienen sincronizadas con timestamps.
El servicio de dominio LyricsSyncService estimará los timestamps.
"""
import requests
import time
from typing import Optional
from src.domain.entities.song import Lyrics, LyricLine
from src.domain.repositories.lyric_repository import LyricRepository


class LyricsOvhClient(LyricRepository):
    """Adaptador para la API de lyrics.ovh (gratuita, sin auth)."""

    BASE_URL = "https://api.lyrics.ovh/v1"
    RATE_LIMIT_DELAY = 0.5

    def __init__(self):
        self._session = requests.Session()
        self._last_request_time = 0

    def _request(self, artist: str, title: str) -> Optional[dict]:
        elapsed = time.time() - self._last_request_time
        if elapsed < self.RATE_LIMIT_DELAY:
            time.sleep(self.RATE_LIMIT_DELAY - elapsed)

        url = f"{self.BASE_URL}/{requests.utils.quote(artist)}/{requests.utils.quote(title)}"

        try:
            response = self._session.get(url, timeout=10)
            self._last_request_time = time.time()

            if response.status_code == 404:
                return None

            response.raise_for_status()
            return response.json()
        except requests.RequestException:
            return None

    def get_lyrics(self, artist: str, title: str) -> Optional[Lyrics]:
        data = self._request(artist, title)

        if not data or "lyrics" not in data:
            return None

        lyrics_text = data["lyrics"]

        # lyrics.ovh devuelve letras planas, no sincronizadas
        lines = [
            LyricLine(timestamp_seconds=0.0, text=line.strip())
            for line in lyrics_text.split("\n")
            if line.strip()
        ]

        return Lyrics(
            song_id=f"{artist}-{title}",
            lines=lines,
            source="lyrics.ovh"
        )

    def search_by_lyric(self, lyric_snippet: str) -> list:
        """lyrics.ovh no soporta búsqueda inversa por letra."""
        return []