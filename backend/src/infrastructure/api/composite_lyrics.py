"""
Adaptador compuesto: prueba varias fuentes de letras en orden y devuelve la
mejor. Prefiere letras sincronizadas (con tiempos reales) sobre las planas.
"""
from typing import Optional, Sequence

from src.domain.entities.song import Lyrics
from src.domain.repositories.lyric_repository import LyricRepository


class CompositeLyricRepository(LyricRepository):
    def __init__(self, sources: Sequence[LyricRepository]):
        self._sources = list(sources)

    def get_lyrics(self, artist: str, title: str) -> Optional[Lyrics]:
        fallback: Optional[Lyrics] = None
        for source in self._sources:
            lyrics = source.get_lyrics(artist, title)
            if not lyrics or not lyrics.lines:
                continue
            if lyrics.is_synced():
                return lyrics
            fallback = fallback or lyrics
        return fallback

    def search_by_lyric(self, lyric_snippet: str) -> list:
        for source in self._sources:
            found = source.search_by_lyric(lyric_snippet)
            if found:
                return found
        return []
