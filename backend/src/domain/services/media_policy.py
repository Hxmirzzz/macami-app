"""
Servicio de dominio: política de imágenes aceptadas.
Valida por contenido real (magic bytes), no por lo que declare el cliente.
"""
from typing import Optional

MAX_IMAGE_BYTES = 5 * 1024 * 1024

_SIGNATURES = (
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
)


def detect_image_type(data: bytes) -> Optional[str]:
    for sig, mime in _SIGNATURES:
        if data.startswith(sig):
            return mime
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def validate_image(data: bytes) -> str:
    """Devuelve el MIME real o lanza ValueError."""
    if not data:
        raise ValueError("Archivo vacío")
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("Imagen demasiado grande (máx. 5 MB)")
    mime = detect_image_type(data)
    if mime is None:
        raise ValueError("Formato no permitido (solo JPEG, PNG o WebP)")
    return mime
