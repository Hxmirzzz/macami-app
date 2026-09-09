"""
Puerto: Repositorio de Letras
Define el contrato para obtener letras sincronizadas.
Principio ISP: Interfaz pequeña y específica.
"""
from abc import ABC, abstractmethod
from typing import Optional
from src.domain.entities.song import Lyrics


class LyricRepository(ABC):
    """Puerto para obtener letras de canciones."""

    @abstractmethod
    def get_lyrics(self, artist: str, title: str) -> Optional[Lyrics]:
        """Obtiene letras para una canción específica."""
        pass

    @abstractmethod
    def search_by_lyric(self, lyric_snippet: str) -> list:
        """Busca canciones por un fragmento de letra."""
        pass