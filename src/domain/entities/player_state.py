"""
Entidad de dominio: Estado del reproductor
Mantiene el estado de reproducción sin depender de ninguna librería externa.
"""
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional


class PlayerStatus(Enum):
    IDLE = auto()
    PLAYING = auto()
    PAUSED = auto()
    STOPPED = auto()
    ERROR = auto()


@dataclass
class PlayerState:
    """Estado puro del reproductor (sin dependencias de pygame, etc)."""
    status: PlayerStatus = PlayerStatus.IDLE
    current_time_ms: int = 0
    total_duration_ms: int = 0
    current_song_id: Optional[str] = None
    volume: float = 1.0

    @property
    def progress(self) -> float:
        if self.total_duration_ms <= 0:
            return 0.0
        return min(self.current_time_ms / self.total_duration_ms, 1.0)

    @property
    def is_playing(self) -> bool:
        return self.status == PlayerStatus.PLAYING

    @property
    def is_paused(self) -> bool:
        return self.status == PlayerStatus.PAUSED

    def formatted_current_time(self) -> str:
        return self._format_ms(self.current_time_ms)

    def formatted_total_time(self) -> str:
        return self._format_ms(self.total_duration_ms)

    @staticmethod
    def _format_ms(ms: int) -> str:
        total_seconds = ms // 1000
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        return f"{minutes:02d}:{seconds:02d}"