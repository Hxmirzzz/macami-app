"""
Carga datos de ejemplo FICTICIOS (Ana y Luis) para probar la app.
    python -m src.tools.seed_demo
"""
from datetime import date, datetime, timedelta, timezone

from src.application.use_cases.manage_notes import ManageNotesUseCase
from src.domain.entities.note import NoteKind
from src.infrastructure.config.storage_config import StorageConfig
from src.infrastructure.storage.factory import build_storage


def main() -> None:
    notes, media = build_storage(StorageConfig.from_env())
    if notes.list():
        print("Ya hay notas: no se cargan datos de ejemplo.")
        return
    uc = ManageNotesUseCase(notes, media)
    uc.create_note(NoteKind.DEDICATION, "Para empezar el día", "Pensé en ti al escuchar esta.", author="Luis")
    uc.create_note(NoteKind.MOMENT, "El primer café", "Hablamos tres horas.", event_date=date(2024, 3, 9))
    uc.create_note(NoteKind.MOMENT, "El viaje a la playa", "Llovió y fue perfecto.", event_date=date(2024, 8, 17))
    uc.create_note(NoteKind.OPEN_WHEN, "Cuando me extrañes", "Cierra los ojos, estoy cerca.")
    uc.create_note(NoteKind.OPEN_WHEN, "En nuestro aniversario", "Gracias por otro año.",
                   unlock_at=datetime.now(timezone.utc) + timedelta(days=30))
    print("Datos de ejemplo cargados.")


if __name__ == "__main__":
    main()
