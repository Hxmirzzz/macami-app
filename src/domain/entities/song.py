"""
Entidad de dominio: Canción
Principio SRP: Solo representa datos y comportamiento de una canción.
"""
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass(frozen=True)
class Song:
    """Entidad inmutable que representa una canción."""
    id: str
    title: str
    artist: str
    album: str
    duration_seconds: int
    preview_url: Optional[str] = None
    cover_url: Optional[str] = None
    track_position: Optional[int] = None

    def __post_init__(self):
        if not self.id or not self.title or not self.artist:
            raise ValueError("Song requires id, title and artist")

    @property
    def formatted_duration(self) -> str:
        minutes = self.duration_seconds // 60
        seconds = self.duration_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"


@dataclass(frozen=True)
class LyricLine:
    """Línea de letra con timestamp para sincronización."""
    timestamp_seconds: float
    text: str

    def __post_init__(self):
        if self.timestamp_seconds < 0:
            raise ValueError("Timestamp cannot be negative")


@dataclass
class Lyrics:
    """Colección de líneas de letra sincronizadas."""
    song_id: str
    lines: List[LyricLine] = field(default_factory=list)
    source: str = "unknown"

    def get_line_at(self, timestamp: float) -> Optional[LyricLine]:
        """Obtiene la línea activa en un timestamp dado."""
        current = None
        for line in self.lines:
            if line.timestamp_seconds <= timestamp:
                current = line
            else:
                break
        return current

    def get_next_line(self, timestamp: float) -> Optional[LyricLine]:
        """Obtiene la siguiente línea después del timestamp actual."""
        for i, line in enumerate(self.lines):
            if line.timestamp_seconds > timestamp:
                return line
        return None

    def is_synced(self) -> bool:
        """Verifica si las letras tienen timestamps reales (no dummy)."""
        if len(self.lines) < 2:
            return False
        timestamps = [l.timestamp_seconds for l in self.lines]
        return len(set(timestamps)) > 1 and max(timestamps) > 0