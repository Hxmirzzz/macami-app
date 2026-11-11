"""
Sanitizador de imágenes: re-codifica la imagen para eliminar metadatos EXIF
(ubicación GPS, modelo de cámara, fecha) y limita la resolución máxima.
Requiere Pillow.
"""
import io
from typing import Tuple

from PIL import Image, ImageOps

MAX_SIDE = 2048

_FORMATS = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}


def sanitize_image(data: bytes, content_type: str) -> Tuple[bytes, str]:
    """Devuelve (bytes_limpios, mime). Lanza ValueError si no es una imagen válida."""
    fmt = _FORMATS.get(content_type)
    if fmt is None:
        raise ValueError("Tipo de contenido no permitido")
    try:
        with Image.open(io.BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)  # aplica la rotación antes de borrar EXIF
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            if fmt == "JPEG" and img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            out = io.BytesIO()
            # No se pasa exif= ni info: el resultado no conserva metadatos.
            img.save(out, format=fmt)
            return out.getvalue(), content_type
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Imagen inválida o corrupta") from exc
