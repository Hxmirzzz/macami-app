"""
Interfaces de presentación (Puertos de salida de la capa de aplicación).
Principio ISP: Interfaces pequeñas y específicas.
"""
from abc import ABC, abstractmethod
from src.application.dto.song_dto import SearchResultDTO, LyricDisplayDTO, SongDTO


class SearchPresenter(ABC):
    """Puerto para presentar resultados de búsqueda."""

    @abstractmethod
    def present_search_results(self, result: SearchResultDTO) -> None:
        pass

    @abstractmethod
    def present_search_error(self, error: str) -> None:
        pass

    @abstractmethod
    def present_loading(self, message: str) -> None:
        pass


class PlayerPresenter(ABC):
    """Puerto para presentar estado del reproductor."""

    @abstractmethod
    def present_now_playing(self, song: SongDTO) -> None:
        pass

    @abstractmethod
    def present_lyrics(self, lyrics: LyricDisplayDTO) -> None:
        pass

    @abstractmethod
    def present_player_state(self, state: dict) -> None:
        pass

    @abstractmethod
    def present_error(self, error: str) -> None:
        pass

    @abstractmethod
    def present_finished(self) -> None:
        pass