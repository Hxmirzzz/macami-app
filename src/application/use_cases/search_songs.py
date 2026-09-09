"""
Caso de Uso: Buscar Canciones
Orquesta la búsqueda de canciones usando el repositorio.
Principio SRP: Solo coordina la búsqueda, no sabe de APIs ni de UI.
"""
from typing import Optional
from src.domain.repositories.song_repository import SongRepository
from src.domain.repositories.cache_repository import CacheRepository
from src.application.dto.song_dto import SongDTO, SearchResultDTO
from src.application.interfaces.presenter import SearchPresenter


class SearchSongsUseCase:
    """Caso de uso para buscar canciones por título/artista."""

    def __init__(
        self,
        song_repo: SongRepository,
        cache_repo: CacheRepository,
        presenter: SearchPresenter
    ):
        self._song_repo = song_repo
        self._cache_repo = cache_repo
        self._presenter = presenter

    def execute(self, query: str, limit: int = 10) -> None:
        if not query or not query.strip():
            self._presenter.present_search_error("La búsqueda no puede estar vacía")
            return

        self._presenter.present_loading(f"Buscando: '{query}'...")

        # Intentar caché primero
        cache_key = f"search:{query.lower().strip()}:{limit}"
        cached = self._cache_repo.get(cache_key)

        if cached:
            self._presenter.present_search_results(cached)
            return

        try:
            songs = self._song_repo.search(query, limit)

            dtos = [
                SongDTO(
                    id=s.id,
                    title=s.title,
                    artist=s.artist,
                    album=s.album,
                    duration=s.formatted_duration,
                    preview_available=s.preview_url is not None,
                    cover_url=s.cover_url
                )
                for s in songs
            ]

            result = SearchResultDTO(
                query=query,
                songs=dtos,
                total_results=len(dtos),
                source="deezer"
            )

            # Guardar en caché
            self._cache_repo.set(cache_key, result, ttl_seconds=600)

            self._presenter.present_search_results(result)

        except Exception as e:
            self._presenter.present_search_error(f"Error en búsqueda: {str(e)}")