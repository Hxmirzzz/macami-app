"""
Configuración de almacenamiento y seguridad, leída SOLO de variables de entorno.
Nada personal ni secreto vive en el código (ver .env.example).
"""
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Tuple


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


@dataclass(frozen=True)
class StorageConfig:
    driver: str = "sqlite"                 # sqlite | supabase
    data_dir: Path = Path("data")
    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_bucket: str = "macami-media"
    api_token: str = ""                    # token de acceso a /api/notes y /api/media
    cors_origins: Tuple[str, ...] = ("http://localhost:5173",)

    @classmethod
    def from_env(cls) -> "StorageConfig":
        _load_dotenv()
        origins = os.environ.get("MACAMI_CORS_ORIGINS", "http://localhost:5173")
        return cls(
            driver=os.environ.get("MACAMI_STORAGE_DRIVER", "sqlite").strip().lower(),
            data_dir=Path(os.environ.get("MACAMI_DATA_DIR", "data")),
            supabase_url=os.environ.get("SUPABASE_URL", ""),
            supabase_service_key=os.environ.get("SUPABASE_SERVICE_KEY", ""),
            supabase_bucket=os.environ.get("SUPABASE_BUCKET", "macami-media"),
            api_token=os.environ.get("MACAMI_API_TOKEN", ""),
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        )
