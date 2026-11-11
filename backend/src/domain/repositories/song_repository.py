"""
Puerto: Repositorio de Canciones
Define el contrato para buscar y obtener canciones.
El dominio NO sabe qué API se usa (Deezer, Spotify, etc).
Principio DIP: El dominio depende de abstracciones.
"""
from abc import ABC, abstractmethod
from typing import List, Optional
from src.domain.entities.song import Song


class SongRepository(ABC):
    """Puerto para obtener metadatos de canciones."""

    @abstractmethod
    def search(self, query: str, limit: int = 10) -> List[Song]:
        """Busca canciones por título/artista."""
        pass

    @abstractmethod
    def get_by_id(self, song_id: str) -> Optional[Song]:
        """Obtiene una canción por su ID."""
        pass

    @abstractmethod
    def get_chart(self, genre: str = "all", limit: int = 10) -> List[Song]:
        """Obtiene canciones populares/tendencia."""
        pass