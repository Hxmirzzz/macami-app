"""
Caso de Uso: Reproducir Canción
Coordina la carga de audio, letras y reproducción.
Principio SRP: Solo orquesta, no implementa.
"""
from src.domain.repositories.song_repository import SongRepository
from src.domain.repositories.lyric_repository import LyricRepository
from src.domain.repositories.audio_player import AudioPlayer
from src.domain.repositories.cache_repository import CacheRepository
from src.domain.services.lyrics_sync_service import LyricsSyncService
from src.domain.entities.song import Lyrics
from src.application.dto.song_dto import SongDTO, LyricDisplayDTO
from src.application.interfaces.presenter import PlayerPresenter


class PlaySongUseCase:
    """Caso de uso para reproducir una canción con letras sincronizadas."""

    def __init__(
        self,
        song_repo: SongRepository,
        lyric_repo: LyricRepository,
        audio_player: AudioPlayer,
        cache_repo: CacheRepository,
        sync_service: LyricsSyncService,
        presenter: PlayerPresenter
    ):
        self._song_repo = song_repo
        self._lyric_repo = lyric_repo
        self._audio_player = audio_player
        self._cache_repo = cache_repo
        self._sync_service = sync_service
        self._presenter = presenter
        self._current_lyrics: Lyrics = Lyrics(song_id="", lines=[])

    def execute(self, song_id: str) -> bool:
        song = self._song_repo.get_by_id(song_id)
        if not song:
            self._presenter.present_error("Canción no encontrada")
            return False

        if not song.preview_url:
            self._presenter.present_error("Esta canción no tiene preview disponible")
            return False

        # Cargar audio
        if not self._audio_player.load(song.preview_url):
            self._presenter.present_error("No se pudo cargar el audio")
            return False

        # Obtener letras
        self._current_lyrics = self._load_lyrics(song)

        # Presentar canción
        song_dto = SongDTO(
            id=song.id,
            title=song.title,
            artist=song.artist,
            album=song.album,
            duration=song.formatted_duration,
            preview_available=True,
            cover_url=song.cover_url
        )
        self._presenter.present_now_playing(song_dto)

        # Iniciar reproducción
        self._audio_player.play()

        # Callback cuando termine
        self._audio_player.on_finish(lambda: self._presenter.present_finished())

        return True

    def _load_lyrics(self, song) -> Lyrics:
        cache_key = f"lyrics:{song.artist.lower()}:{song.title.lower()}"
        cached = self._cache_repo.get(cache_key)

        if isinstance(cached, Lyrics):
            return cached

        lyrics = self._lyric_repo.get_lyrics(song.artist, song.title)

        if lyrics and lyrics.lines:
            self._cache_repo.set(cache_key, lyrics, ttl_seconds=3600)
            return lyrics

        # Si no hay letras, crear unas estimadas vacías
        return Lyrics(song_id=song.id, lines=[], source="none")

    def update_display(self) -> None:
        """Actualiza la visualización de letras y estado."""
        state = self._audio_player.get_state()

        current_line, next_line = self._sync_service.get_current_and_next(
            self._current_lyrics, state
        )

        lyrics_dto = LyricDisplayDTO(
            current_line=current_line.text if current_line else "",
            next_line=next_line.text if next_line else None,
            progress_percent=state.progress * 100,
            is_synced=self._current_lyrics.is_synced(),
            source=self._current_lyrics.source
        )

        self._presenter.present_lyrics(lyrics_dto)
        self._presenter.present_player_state({
            "status": state.status.name,
            "current_time": state.formatted_current_time(),
            "total_time": state.formatted_total_time(),
            "progress": state.progress,
            "volume": state.volume
        })

    def toggle_pause(self) -> None:
        state = self._audio_player.get_state()
        if state.is_paused:
            self._audio_player.resume()
        elif state.is_playing:
            self._audio_player.pause()

    def stop(self) -> None:
        self._audio_player.stop()