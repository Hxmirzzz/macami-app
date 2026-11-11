"""
DTOs (Data Transfer Objects) para la capa de aplicación.
Separan las entidades de dominio de la interfaz de usuario.
Principio SRP: Cada DTO tiene una sola responsabilidad de transporte.
"""
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class SongDTO:
    """DTO para mostrar información de una canción."""
    id: str
    title: str
    artist: str
    album: str
    duration: str
    preview_available: bool
    cover_url: Optional[str] = None


@dataclass
class SearchResultDTO:
    """DTO para resultados de búsqueda."""
    query: str
    songs: List[SongDTO]
    total_results: int
    source: str


@dataclass
class LyricDisplayDTO:
    """DTO para mostrar letras en la UI."""
    current_line: str
    next_line: Optional[str]
    progress_percent: float
    is_synced: bool
    source: str