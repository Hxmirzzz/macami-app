"""
Servicio de Dominio: Sincronización de Letras
Contiene la lógica de negocio pura para sincronizar letras con audio.
Principio SRP: Solo se encarga de la sincronización.
"""
from typing import Optional, Tuple
from src.domain.entities.song import Lyrics, LyricLine
from src.domain.entities.player_state import PlayerState


class LyricsSyncService:
    """Servicio de dominio para sincronización de letras."""

    def get_current_and_next(
        self,
        lyrics: Lyrics,
        state: PlayerState
    ) -> Tuple[Optional[LyricLine], Optional[LyricLine]]:
        """Obtiene la línea actual y la siguiente basado en el estado del reproductor."""
        if not lyrics.lines:
            return None, None

        current_time_sec = state.current_time_ms / 1000.0

        current_line = lyrics.get_line_at(current_time_sec)
        next_line = lyrics.get_next_line(current_time_sec)

        return current_line, next_line

    def estimate_synced_lyrics(
        self,
        plain_lyrics: str,
        duration_seconds: int
    ) -> Lyrics:
        """
        Cuando las letras no vienen sincronizadas, estima timestamps
        distribuyendo uniformemente las líneas a lo largo de la canción.
        """
        lines_text = [l.strip() for l in plain_lyrics.split("\n") if l.strip()]
        if not lines_text:
            return Lyrics(song_id="estimated", lines=[], source="estimated")

        interval = duration_seconds / len(lines_text)

        synced_lines = [
            LyricLine(timestamp_seconds=i * interval, text=text)
            for i, text in enumerate(lines_text)
        ]

        return Lyrics(
            song_id="estimated",
            lines=synced_lines,
            source="estimated"
        )