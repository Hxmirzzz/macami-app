"""
Configuración de la aplicación.
Centraliza todas las constantes y configuraciones.
Principio SRP: Un solo lugar para toda la config.
"""
import os


class Settings:
    """Configuración centralizada de la aplicación."""

    DEEZER_BASE_URL = "https://api.deezer.com"
    LYRICS_OVH_BASE_URL = "https://api.lyrics.ovh/v1"
    MUSICBRAINZ_BASE_URL = "https://musicbrainz.org/ws/2"

    DEEZER_RATE_LIMIT = 0.2
    LYRICS_OVH_RATE_LIMIT = 0.5
    MUSICBRAINZ_RATE_LIMIT = 1.0

    CACHE_TTL_SEARCH = 600
    CACHE_TTL_LYRICS = 3600
    CACHE_TTL_METADATA = 1800

    AUDIO_FREQUENCY = 22050
    AUDIO_CHANNELS = 2
    AUDIO_BUFFER = 512

    REFRESH_RATE_FPS = 5
    PROGRESS_BAR_WIDTH = 50
    VISUALIZER_WIDTH = 20

    THEMES = ["spotify", "dark", "neon"]
    DEFAULT_THEME = "spotify"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls()