"""
Enhanced Lyrics Player - Arquitectura Hexagonal
================================================
Punto de entrada principal con inyección de dependencias.

Principios SOLID aplicados:
- SRP: Cada módulo tiene una sola responsabilidad
- OCP: Extensible por nuevos adaptadores sin modificar código existente
- LSP: Los adaptadores son intercambiables (Deezer ↔ MusicBrainz, etc.)
- ISP: Puertos pequeños y específicos
- DIP: El dominio depende de abstracciones, no de implementaciones

Arquitectura Hexagonal (Puertos y Adaptadores):
- Domain: Entidades y lógica de negocio pura (sin dependencias externas)
- Application: Casos de uso que orquestan el dominio
- Infrastructure: Adaptadores concretos (APIs, audio, caché)
- Interface Adapters: Adaptadores de UI (CLI, temas, presenters)

APIs utilizadas:
- Deezer API: Metadatos + previews de audio (30s, sin auth)
- lyrics.ovh: Letras completas (sin auth)
- MusicBrainz: Metadatos fallback (sin auth, datos abiertos)
"""

from src.infrastructure.api.deezer_client import DeezerClient
from src.infrastructure.api.lyrics_ovh_client import LyricsOvhClient
from src.infrastructure.audio.pygame_adapter import PygameAudioAdapter
from src.infrastructure.persistence.memory_cache import MemoryCacheRepository
from src.domain.services.lyrics_sync_service import LyricsSyncService
from src.application.use_cases.search_songs import SearchSongsUseCase
from src.application.use_cases.play_song import PlaySongUseCase
from src.interface_adapters.themes.theme_manager import ThemeManager
from src.interface_adapters.cli.views.cli_view import CLIView
from src.interface_adapters.cli.controllers.main_controller import MainController


def create_container():
    """
    Container de Inyección de Dependencias.
    Construye y conecta todos los componentes siguiendo la arquitectura hexagonal.
    """
    song_repo = DeezerClient()
    lyric_repo = LyricsOvhClient()
    audio_player = PygameAudioAdapter()
    cache_repo = MemoryCacheRepository()

    sync_service = LyricsSyncService()

    search_presenter = None
    search_uc = SearchSongsUseCase(song_repo, cache_repo, search_presenter)

    play_presenter = None
    play_uc = PlaySongUseCase(
        song_repo, lyric_repo, audio_player, cache_repo, sync_service, play_presenter
    )

    theme_manager = ThemeManager()
    view = CLIView()

    controller = MainController(
        search_uc, play_uc, sync_service, theme_manager, view
    )

    return controller


def main():
    controller = create_container()
    controller.run()


if __name__ == "__main__":
    main()