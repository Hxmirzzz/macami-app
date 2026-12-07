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
    admin_password: str = ""               # tu clave: crear, editar y borrar
    admin_user: str = "admin"              # tu usuario
    session_secret: str = ""               # firma de sesiones
    cors_origins: Tuple[str, ...] = ("http://localhost:5173",)
    web_dir: str = ""                      # web compilada a servir (producción)
    youtube_api_key: str = ""              # búsqueda de canciones completas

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
            admin_password=os.environ.get("MACAMI_ADMIN_PASSWORD", ""),
            admin_user=os.environ.get("MACAMI_ADMIN_USER", "admin"),
            session_secret=os.environ.get("MACAMI_SESSION_SECRET", ""),
            web_dir=os.environ.get("MACAMI_WEB_DIR", ""),
            youtube_api_key=os.environ.get("MACAMI_YOUTUBE_API_KEY", ""),
            cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
        )
