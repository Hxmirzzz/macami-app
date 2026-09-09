"""
Adaptador: Reproductor de Audio con Pygame
Implementa el puerto AudioPlayer.
Principio OCP: Se puede reemplazar por VLC, ffplay, etc.
Principio DIP: Depende de la abstracción AudioPlayer.
"""
import time
import threading
import tempfile
import requests
import os
from typing import Optional, Callable
from src.domain.repositories.audio_player import AudioPlayer
from src.domain.entities.player_state import PlayerState, PlayerStatus


class PygameAudioAdapter(AudioPlayer):
    """Adaptador de audio usando pygame.mixer."""

    def __init__(self):
        self._state = PlayerState()
        self._start_time: Optional[float] = None
        self._pause_time_ms: int = 0
        self._on_finish_callback: Optional[Callable[[], None]] = None
        self._monitor_thread: Optional[threading.Thread] = None
        self._temp_file: Optional[str] = None
        self._initialized = False
        self._init_pygame()

    def _init_pygame(self):
        try:
            import pygame
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            self._initialized = True
            self._pygame = pygame
        except ImportError:
            self._initialized = False
            self._pygame = None

    def _download_preview(self, url: str) -> Optional[str]:
        """Descarga el preview a un archivo temporal."""
        try:
            response = requests.get(url, timeout=15, stream=True)
            response.raise_for_status()

            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                return f.name
        except Exception:
            return None

    def load(self, audio_url: str) -> bool:
        if not self._initialized:
            return False

        self.stop()

        if audio_url.startswith("http"):
            self._temp_file = self._download_preview(audio_url)
            if not self._temp_file:
                return False
            file_path = self._temp_file
        else:
            file_path = audio_url

        try:
            self._pygame.mixer.music.load(file_path)

            sound = self._pygame.mixer.Sound(file_path)
            duration_ms = int(sound.get_length() * 1000)

            self._state = PlayerState(
                status=PlayerStatus.IDLE,
                current_time_ms=0,
                total_duration_ms=duration_ms
            )
            return True

        except Exception:
            return False

    def play(self) -> bool:
        if not self._initialized:
            return False

        try:
            self._pygame.mixer.music.play()
            self._start_time = time.time()
            self._pause_time_ms = 0
            self._state.status = PlayerStatus.PLAYING

            self._start_monitor()
            return True
        except Exception:
            return False

    def pause(self) -> None:
        if self._initialized and self._state.is_playing:
            self._pygame.mixer.music.pause()
            self._pause_time_ms = self._get_elapsed_ms()
            self._state.status = PlayerStatus.PAUSED

    def resume(self) -> None:
        if self._initialized and self._state.is_paused:
            self._pygame.mixer.music.unpause()
            self._start_time = time.time() - (self._pause_time_ms / 1000)
            self._state.status = PlayerStatus.PLAYING

    def stop(self) -> None:
        if self._initialized:
            self._pygame.mixer.music.stop()

        self._state.status = PlayerStatus.STOPPED
        self._start_time = None
        self._pause_time_ms = 0

        if self._monitor_thread and self._monitor_thread.is_alive():
            self._monitor_thread = None

        if self._temp_file and os.path.exists(self._temp_file):
            try:
                os.remove(self._temp_file)
            except OSError:
                pass
            self._temp_file = None

    def set_volume(self, volume: float) -> None:
        if self._initialized:
            self._pygame.mixer.music.set_volume(max(0.0, min(1.0, volume)))
            self._state.volume = volume

    def get_state(self) -> PlayerState:
        if self._state.is_playing and self._start_time:
            self._state.current_time_ms = self._get_elapsed_ms()
        return self._state

    def seek(self, position_ms: int) -> None:
        pass

    def is_playing(self) -> bool:
        if not self._initialized:
            return False
        return self._pygame.mixer.music.get_busy()

    def on_finish(self, callback: Callable[[], None]) -> None:
        self._on_finish_callback = callback

    def _get_elapsed_ms(self) -> int:
        if self._start_time is None:
            return self._pause_time_ms
        elapsed = (time.time() - self._start_time) * 1000
        return int(elapsed + self._pause_time_ms)

    def _start_monitor(self):
        def monitor():
            while self._state.is_playing:
                if not self.is_playing() and self._state.is_playing:
                    self._state.status = PlayerStatus.STOPPED
                    if self._on_finish_callback:
                        self._on_finish_callback()
                    break
                time.sleep(0.5)

        self._monitor_thread = threading.Thread(target=monitor, daemon=True)
        self._monitor_thread.start()