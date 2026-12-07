"""
Adaptador: LRCLIB (lrclib.net). API gratuita, sin autenticación, que devuelve
letras sincronizadas en formato LRC con timestamps reales.
Implementa el puerto LyricRepository.

Nota: las letras son de terceros y tienen derechos de autor; la app solo las
muestra, no las almacena.
"""
import re
from typing import List, Optional

import requests

from src.domain.entities.song import LyricLine, Lyrics
from src.domain.repositories.lyric_repository import LyricRepository

_TS_RE = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")


def parse_lrc(lrc_text: str) -> List[LyricLine]:
    """Convierte texto LRC en líneas ordenadas por tiempo."""
    lines: List[LyricLine] = []
    for raw in lrc_text.splitlines():
        stamps = _TS_RE.findall(raw)
        if not stamps:
            continue
        text = _TS_RE.sub("", raw).strip()
        if not text:
            continue
        for minutes, seconds in stamps:
            lines.append(
                LyricLine(timestamp_seconds=int(minutes) * 60 + float(seconds), text=text)
            )
    lines.sort(key=lambda l: l.timestamp_seconds)
    return lines


class LrclibClient(LyricRepository):
    BASE_URL = "https://lrclib.net/api"

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "MacamiApp/1.0 (open-source)"})

    def get_lyrics(self, artist: str, title: str) -> Optional[Lyrics]:
        try:
            r = self._session.get(
                f"{self.BASE_URL}/get",
                params={"artist_name": artist, "track_name": title},
                timeout=10,
            )
            if r.status_code == 404:
                return None
            r.raise_for_status()
            data = r.json()
        except (requests.RequestException, ValueError):
            return None

        synced = data.get("syncedLyrics")
        if synced:
            lines = parse_lrc(synced)
            if lines:
                return Lyrics(song_id=f"{artist}-{title}", lines=lines, source="lrclib")

        plain = data.get("plainLyrics")
        if plain:
            lines = [
                LyricLine(timestamp_seconds=0.0, text=t.strip())
                for t in plain.split("\n") if t.strip()
            ]
            if lines:
                return Lyrics(song_id=f"{artist}-{title}", lines=lines, source="lrclib")
        return None

    def search_by_lyric(self, lyric_snippet: str) -> list:
        return []
