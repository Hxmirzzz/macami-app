"""
Controlador Principal CLI
Orquesta la interacción entre la vista, los casos de uso y los presenters.
Principio SRP: Solo coordina el flujo de la aplicación CLI.
"""
import time
import sys
import os
from typing import Optional, List

from src.application.use_cases.search_songs import SearchSongsUseCase
from src.application.use_cases.play_song import PlaySongUseCase
from src.application.dto.song_dto import SongDTO, SearchResultDTO
from src.domain.services.lyrics_sync_service import LyricsSyncService
from src.interface_adapters.themes.theme_manager import ThemeManager
from src.interface_adapters.cli.presenters.cli_presenter import CLISearchPresenter, CLIPlayerPresenter
from src.interface_adapters.cli.views.cli_view import CLIView


class MainController:
    """Controlador principal de la aplicación CLI."""

    def __init__(
        self,
        search_use_case: SearchSongsUseCase,
        play_use_case: PlaySongUseCase,
        sync_service: LyricsSyncService,
        theme_manager: ThemeManager,
        view: CLIView
    ):
        self._search_uc = search_use_case
        self._play_uc = play_use_case
        self._sync_service = sync_service
        self._theme = theme_manager
        self._view = view
        self._search_presenter = CLISearchPresenter(theme_manager)
        self._player_presenter = CLIPlayerPresenter(theme_manager)
        self._last_search_results: List[SongDTO] = []
        self._visual_effects = True

    def run(self) -> None:
        """Bucle principal de la aplicación."""
        self._view.show_welcome()
        self._check_dependencies()

        while True:
            print("\nOpciones:")
            print("  1. 🔍 Buscar canción")
            print("  2. 🔥 Charts populares")
            print("  3. 📖 Instrucciones")
            print("  4. ❌ Salir")

            choice = input("\nElige opción: ").strip()

            if choice == "1":
                self._handle_search()
            elif choice == "2":
                self._handle_charts()
            elif choice == "3":
                self._show_instructions()
            elif choice == "4":
                if self._view.confirm_exit():
                    break
            else:
                self._view.show_message("Opción inválida", "error")

        print("\n👋 ¡Hasta luego!\n")

    def _check_dependencies(self) -> None:
        missing = []
        try:
            import pygame
        except ImportError:
            missing.append("pygame")

        try:
            import requests
        except ImportError:
            missing.append("requests")

        if missing:
            self._view.show_message(
                f"Para funcionalidad completa instala: pip install {' '.join(missing)}",
                "warning"
            )

    def _handle_search(self) -> None:
        query = self._view.prompt_search()
        if not query:
            return

        capture = ResultCapturePresenter(self._theme)

        original_presenter = self._search_uc._presenter
        self._search_uc._presenter = capture

        self._search_uc.execute(query, limit=10)

        self._search_uc._presenter = original_presenter

        self._last_search_results = capture.result.songs if capture.result else []

        if capture.result:
            self._search_presenter.present_search_results(capture.result)

        if self._last_search_results:
            selected = self._view.prompt_song_selection(len(self._last_search_results))
            if selected is not None:
                self._play_song(self._last_search_results[selected])

    def _handle_charts(self) -> None:
        self._view.show_message("Cargando charts...", "info")
        self._view.show_message("Usa la búsqueda para encontrar música popular", "info")

    def _play_song(self, song_dto: SongDTO) -> None:
        self._play_uc._presenter = self._player_presenter

        if not self._play_uc.execute(song_dto.id):
            return

        self._view.clear()
        print(self._theme.hide_cursor(), end="")

        try:
            while True:
                self._play_uc.update_display()

                from src.domain.entities.player_state import PlayerState
                state = self._play_uc._audio_player.get_state()

                current_line, next_line = self._sync_service.get_current_and_next(
                    self._play_uc._current_lyrics, state
                )

                from src.application.dto.song_dto import LyricDisplayDTO
                lyrics_dto = LyricDisplayDTO(
                    current_line=current_line.text if current_line else "",
                    next_line=next_line.text if next_line else None,
                    progress_percent=state.progress * 100,
                    is_synced=self._play_uc._current_lyrics.is_synced(),
                    source=self._play_uc._current_lyrics.source
                )

                screen = self._player_presenter.render_player_screen(
                    song_dto, lyrics_dto, {
                        "status": state.status.name,
                        "current_time": state.formatted_current_time(),
                        "total_time": state.formatted_total_time(),
                        "progress": state.progress,
                        "volume": state.volume
                    },
                    visualizer_enabled=self._visual_effects
                )

                print(self._theme.move_cursor_home(), end="")
                print(screen)

                key = self._check_input()
                if key:
                    if key == " ":
                        self._play_uc.toggle_pause()
                    elif key == "t":
                        self._theme.next_theme()
                    elif key == "v":
                        self._visual_effects = not self._visual_effects
                    elif key == "q":
                        break

                self._player_presenter.increment_frame()
                time.sleep(0.2)

                if not self._play_uc._audio_player.is_playing() and not state.is_paused:
                    break

        except KeyboardInterrupt:
            pass
        finally:
            self._play_uc.stop()
            print(self._theme.show_cursor(), end="")
            self._view.clear()

    def _check_input(self) -> Optional[str]:
        try:
            if os.name == "nt":
                import msvcrt
                if msvcrt.kbhit():
                    return msvcrt.getch().decode("utf-8", errors="ignore").lower()
            else:
                import select
                import termios
                import tty

                fd = sys.stdin.fileno()
                old_settings = termios.tcgetattr(fd)
                try:
                    tty.setcbreak(fd)
                    if select.select([sys.stdin], [], [], 0)[0]:
                        return sys.stdin.read(1).lower()
                finally:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        except Exception:
            pass
        return None

    def _show_instructions(self) -> None:
        print("\n📖 INSTRUCCIONES:")
        print("=" * 40)
        print("1. Busca cualquier canción por título o artista")
        print("2. Selecciona una canción de los resultados")
        print("3. Durante la reproducción:")
        print("   • ESPACIO: Pausar / Reanudar")
        print("   • T: Cambiar tema visual")
        print("   • V: Activar/desactivar efectos")
        print("   • Q: Salir de la reproducción")
        print("\nLas letras se obtienen automáticamente de lyrics.ovh")
        print("El audio son previews de 30 segundos de Deezer")
        print("=" * 40)


class ResultCapturePresenter:
    """Presenter auxiliar para capturar resultados de búsqueda."""

    def __init__(self, theme_manager: ThemeManager):
        self._theme = theme_manager
        self.result: Optional[SearchResultDTO] = None

    def present_search_results(self, result: SearchResultDTO) -> None:
        self.result = result

    def present_search_error(self, error: str) -> None:
        pass

    def present_loading(self, message: str) -> None:
        pass