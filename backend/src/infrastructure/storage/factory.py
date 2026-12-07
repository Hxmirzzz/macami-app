"""
Fábrica de adaptadores de almacenamiento según MACAMI_STORAGE_DRIVER.
Para añadir otro backend (R2, PocketBase...) basta con implementar los
puertos NoteRepository y MediaStorage y registrarlo aquí.
"""
from typing import Tuple

from src.domain.repositories.media_storage import MediaStorage
from src.domain.repositories.note_repository import NoteRepository
from src.domain.repositories.state_repository import StateRepository
from src.infrastructure.config.storage_config import StorageConfig
from src.infrastructure.storage.local_media_storage import LocalMediaStorage
from src.infrastructure.storage.sqlite_note_repository import SqliteNoteRepository
from src.infrastructure.storage.state_stores import (
    SqliteStateRepository,
    SupabaseStateRepository,
)
from src.infrastructure.storage.supabase_stores import (
    SupabaseMediaStorage,
    SupabaseNoteRepository,
)


def build_storage(config: StorageConfig) -> Tuple[NoteRepository, MediaStorage]:
    if config.driver == "sqlite":
        return (
            SqliteNoteRepository(config.data_dir / "macami.db"),
            LocalMediaStorage(config.data_dir / "uploads"),
        )
    if config.driver == "supabase":
        if not config.supabase_url or not config.supabase_service_key:
            raise ValueError(
                "MACAMI_STORAGE_DRIVER=supabase requiere SUPABASE_URL y SUPABASE_SERVICE_KEY"
            )
        return (
            SupabaseNoteRepository(config.supabase_url, config.supabase_service_key),
            SupabaseMediaStorage(
                config.supabase_url, config.supabase_service_key, config.supabase_bucket
            ),
        )
    raise ValueError(f"Driver de almacenamiento desconocido: {config.driver!r}")


def build_state(config: StorageConfig) -> StateRepository:
    if config.driver == "supabase":
        return SupabaseStateRepository(config.supabase_url, config.supabase_service_key)
    return SqliteStateRepository(config.data_dir / "macami.db")
