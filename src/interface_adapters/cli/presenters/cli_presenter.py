"""
Presenters CLI
Implementan las interfaces de la capa de aplicación para la terminal.
Principio DIP: Dependen de abstracciones (SearchPresenter, PlayerPresenter).
"""
import math
from typing import Optional
from src.application.interfaces.presenter import SearchPresenter, PlayerPresenter
from src.application.dto.song_dto import SearchResultDTO, LyricDisplayDTO, SongDTO
from src.interface_adapters.themes.theme_manager import ThemeManager


class CLISearchPresenter(SearchPresenter):
    """Presenter para resultados de búsqueda en terminal."""

    def __init__(self, theme_manager: ThemeManager):
        self._theme = theme_manager

    def present_search_results(self, result: SearchResultDTO) -> None:
        t = self._theme.current
        r = self._theme.reset()

        print(f"\n{t.primary}{'═' * 60}{r}")
        print(f"{t.accent}  Resultados para: '{result.query}'{r}")
        print(f"{t.primary}{'═' * 60}{r}\n")

        if not result.songs:
            print(f"{t.muted}  No se encontraron canciones.{r}\n")
            return

        for i, song in enumerate(result.songs, 1):
            preview_icon = "🔊" if song.preview_available else "🔇"
            print(f"  {t.secondary}[{i}]{r} {preview_icon} {t.primary}{song.title}{r}")
            print(f"      {t.muted}🎤 {song.artist}  💿 {song.album}  ⏱️ {song.duration}{r}")
            print()

        print(f"{t.muted}  Total: {result.total_results} canciones | Fuente: {result.source}{r}\n")

    def present_search_error(self, error: str) -> None:
        t = self._theme.current
        r = self._theme.reset()
        print(f"{t.error}❌ {error}{r}\n")

    def present_loading(self, message: str) -> None:
        t = self._theme.current
        r = self._theme.reset()
        print(f"{t.accent}⏳ {message}{r}")


class CLIPlayerPresenter(PlayerPresenter):
    """Presenter para el reproductor en terminal."""

    def __init__(self, theme_manager: ThemeManager):
        self._theme = theme_manager
        self._last_display = ""
        self._animation_frame = 0

    def present_now_playing(self, song: SongDTO) -> None:
        t = self._theme.current
        r = self._theme.reset()
        print(f"\n{t.accent}🎵 Reproduciendo: {t.primary}{song.title}{r}")
        print(f"{t.secondary}   🎤 {song.artist}  💿 {song.album}  ⏱️ {song.duration}{r}\n")

    def present_lyrics(self, lyrics: LyricDisplayDTO) -> None:
        pass

    def present_player_state(self, state: dict) -> None:
        pass

    def present_error(self, error: str) -> None:
        t = self._theme.current
        r = self._theme.reset()
        print(f"{t.error}❌ {error}{r}\n")

    def present_finished(self) -> None:
        t = self._theme.current
        r = self._theme.reset()
        print(f"\n{t.accent}✅ Reproducción finalizada{r}\n")

    def render_player_screen(
        self,
        song: SongDTO,
        lyrics: LyricDisplayDTO,
        state: dict,
        visualizer_enabled: bool = True
    ) -> str:
        """Renderiza la pantalla completa del reproductor como string."""
        t = self._theme.current
        r = self._theme.reset()
        lines = []

        lines.append(f"{t.accent}{t.border_char * 70}{r}")
        lines.append(f"{t.primary}{'♪ ENHANCED LYRICS PLAYER ♪'.center(70)}{r}")
        lines.append(f"{t.accent}{t.border_char * 70}{r}")
        lines.append("")

        lines.append(f"{t.primary}🎵 {song.title}{r}")
        lines.append(f"{t.secondary}🎤 {song.artist}  💿 {song.album}{r}")
        lines.append("")

        progress = state.get("progress", 0)
        bar = self._build_progress_bar(progress)
        lines.append(f"{t.secondary}⏱️  {bar}{r}")
        lines.append(f"{t.muted}    {state.get('current_time', '00:00')} / {state.get('total_time', '00:00')}{r}".center(70))
        lines.append("")

        status = state.get("status", "IDLE")
        if status == "PAUSED":
            lines.append(f"{t.muted}{'⏸️  PAUSADO'.center(70)}{r}")
        else:
            icons = ["▶️", "🔊"] if self._animation_frame % 20 < 10 else ["🎵", "🎶"]
            lines.append(f"{t.primary}{f'{icons[0]} REPRODUCIENDO'.center(70)}{r}")
        lines.append("")

        if visualizer_enabled and status == "PLAYING":
            vis = self._build_visualizer()
            lines.append(f"{t.secondary}🎚️  {vis}{r}")
            lines.append("")

        lines.append(f"{t.accent}{'🎤 LETRAS'.center(70)}{r}")
        lines.append(f"{t.primary}{'▄' * 70}{r}")
        lines.append("")

        if lyrics.current_line:
            icon = "✨" if self._animation_frame % 30 < 15 else "🎯"
            lines.append(f"{t.primary}{f'{icon} {lyrics.current_line}'.center(70)}{r}")
        else:
            lines.append(f"{t.muted}{'🎯 Esperando letra...'.center(70)}{r}")

        lines.append("")

        if lyrics.next_line:
            lines.append(f"{t.secondary}{f'📝 Próxima: {lyrics.next_line}'.center(70)}{r}")

        lines.append("")
        lines.append(f"{t.primary}{'▀' * 70}{r}")
        lines.append("")

        lines.append(f"{t.secondary}⌨️  CONTROLES:{r}")
        lines.append(f"{t.muted}   ⏯️  [ESPACIO] Pausar/Reanudar{r}")
        lines.append(f"{t.muted}   🎨 [T] Cambiar Tema{r}")
        lines.append(f"{t.muted}   ✨ [V] Toggle Efectos{r}")
        lines.append(f"{t.muted}   ❌ [Q] Salir{r}")
        lines.append("")

        sync_status = "SINCRONIZADAS" if lyrics.is_synced else "ESTIMADAS"
        info = f"Tema: {t.current.name.upper()} | Efectos: {'ON' if visualizer_enabled else 'OFF'} | Letras: {sync_status}"
        lines.append(f"{t.muted}{info.center(70)}{r}")

        return "\n".join(lines) + r

    def _build_progress_bar(self, progress: float, width: int = 50) -> str:
        t = self._theme.current
        filled = int(width * progress)
        pulse_pos = filled - 1 if filled > 0 else 0

        bar = ""
        for i in range(width):
            if i < filled - 1:
                bar += t.primary + t.progress_filled
            elif i == pulse_pos and self._animation_frame % 10 < 5:
                bar += t.accent + t.progress_pulse
            elif i == pulse_pos:
                bar += t.primary + t.progress_filled
            else:
                bar += t.muted + t.progress_empty

        return bar + self._theme.reset()

    def _build_visualizer(self, width: int = 20) -> str:
        t = self._theme.current
        vis = ""
        for i in range(width):
            height = abs(math.sin(i * 0.5 + self._animation_frame * 0.1))
            if height > 0.7:
                vis += t.accent + "▓"
            elif height > 0.4:
                vis += t.primary + "▒"
            else:
                vis += t.muted + "░"
        return vis + self._theme.reset()

    def increment_frame(self):
        self._animation_frame += 1