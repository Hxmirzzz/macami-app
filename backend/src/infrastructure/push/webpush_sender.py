"""Adaptador Web Push (VAPID). Sin cuentas ni servicios de pago."""
import base64
import json
import logging
import os
from typing import Tuple

logger = logging.getLogger("macami")

# Contacto que exige el estándar: "mailto:..." o un dominio https SIN ruta.
CONTACT = os.environ.get("MACAMI_PUSH_CONTACT", "https://github.com")


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def generate_keys() -> Tuple[str, str]:
    """(privada, pública) en el formato base64url que usa Web Push."""
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    private = key.private_numbers().private_value.to_bytes(32, "big")
    public = key.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return _b64(private), _b64(public)


def send_push(subscription: dict, payload: dict, private_key: str, session=None) -> bool:
    """False si el navegador dio de baja el dispositivo."""
    from pywebpush import WebPushException, webpush

    try:
        webpush(
            subscription_info=subscription,
            data=json.dumps(payload),
            vapid_private_key=private_key,
            vapid_claims={"sub": CONTACT},
            ttl=24 * 3600,
            # Sin esto Android puede retener el aviso para ahorrar batería.
            headers={"Urgency": "high"},
            timeout=10,
            requests_session=session,
        )
        return True
    except WebPushException as exc:
        status = getattr(exc.response, "status_code", None)
        if status in (404, 410):
            return False
        logger.warning("No se pudo enviar un aviso (estado %s)", status)
        raise
