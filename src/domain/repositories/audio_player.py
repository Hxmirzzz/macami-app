"""
Puerto: Reproductor de Audio
Define el contrato para reproducir audio.
Principio DIP: El dominio no depende de pygame, vlc, etc.
"""
from abc import ABC, abstractmethod
from typing import Optional, Callable
from src.domain.entities.player_state import PlayerState


class AudioPlayer(ABC):
    """Puerto para controlar la reproducción de audio."""

    @abstractmethod
    def load(self, audio_url: str) -> bool:
        """Carga un archivo de audio desde URL o path."""
        pass

    @abstractmethod
    def play(self) -> bool:
        """Inicia la reproducción."""
        pass

    @abstractmethod
    def pause(self) -> None:
        """Pausa la reproducción."""
        pass

    @abstractmethod
    def resume(self) -> None:
        """Reanuda la reproducción."""
        pass

    @abstractmethod
    def stop(self) -> None:
        """Detiene la reproducción."""
        pass

    @abstractmethod
    def set_volume(self, volume: float) -> None:
        """Establece el volumen (0.0 - 1.0)."""
        pass

    @abstractmethod
    def get_state(self) -> PlayerState:
        """Devuelve el estado actual del reproductor."""
        pass

    @abstractmethod
    def seek(self, position_ms: int) -> None:
        """Salta a una posición específica en milisegundos."""
        pass

    @abstractmethod
    def is_playing(self) -> bool:
        """Verifica si hay audio reproduciéndose."""
        pass

    @abstractmethod
    def on_finish(self, callback: Callable[[], None]) -> None:
        """Registra un callback para cuando termine la canción."""
        pass