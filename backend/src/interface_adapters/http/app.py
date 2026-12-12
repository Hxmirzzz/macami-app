"""
Adaptador de entrada HTTP (FastAPI). Mismo dominio y casos de uso que el CLI.

Ejecutar desde backend/:
    uvicorn src.interface_adapters.http.server:app --reload

Seguridad:
- Login con dos claves: admin (crea/edita/borra) y viewer (solo ve).
- Sin MACAMI_ADMIN_PASSWORD la parte privada queda DESACTIVADA (503).
- Bloqueo temporal tras varios intentos fallidos.
- Imágenes validadas por contenido, limitadas a 5 MB y sin metadatos EXIF.
- Respuestas privadas con Cache-Control: no-store.
"""
import logging
import re
import time
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from typing import Callable, List, Optional
from urllib.parse import urlparse

import requests
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.application.use_cases.manage_accounts import ManageAccountsUseCase, normalize_name
from src.application.use_cases.manage_notes import ManageNotesUseCase, NoteView
from src.application.use_cases.manage_notifications import ManageNotificationsUseCase
from src.domain.entities.note import NoteKind
from src.domain.entities.song import Lyrics
from src.domain.repositories.lyric_repository import LyricRepository
from src.domain.repositories.song_repository import SongRepository
from src.domain.repositories.state_repository import StateRepository
from src.domain.services.lyrics_sync_service import LyricsSyncService
from src.domain.services.media_policy import MAX_IMAGE_BYTES
from src.infrastructure.api.youtube_client import YouTubeClient, YouTubeUnavailable
from src.infrastructure.config.storage_config import StorageConfig
from src.infrastructure.push.webpush_sender import generate_keys, send_push
from src.infrastructure.storage.supabase_stores import explain_error
from src.infrastructure.security.auth import ADMIN, VIEWER, AuthService, RateLimiter

logger = logging.getLogger("macami")

PREVIEW_SECONDS = 30
MAX_AUDIO_BYTES = 3 * 1024 * 1024
REQUESTS_PER_MINUTE = 300

CONTENT_SECURITY_POLICY = "; ".join([
    "default-src 'self'",
    # Reproductor oficial de YouTube para dedicar canciones completas.
    "script-src 'self' https://www.youtube.com",
    "frame-src https://www.youtube-nocookie.com https://www.youtube.com",
    "img-src 'self' data: blob: https://*.dzcdn.net https://*.supabase.co https://i.ytimg.com",
    "style-src 'self' 'unsafe-inline'",
    "font-src 'self' data:",
    "object-src 'none'",
    "base-uri 'none'",
    "frame-ancestors 'none'",
])


def download_preview(url: str) -> bytes:
    """Solo descarga del CDN de Deezer (evita SSRF)."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not (parsed.hostname or "").endswith(".dzcdn.net"):
        raise ValueError("Origen de audio no permitido")
    r = requests.get(url, timeout=15, allow_redirects=False)
    r.raise_for_status()
    if r.status_code != 200 or len(r.content) > MAX_AUDIO_BYTES:
        raise ValueError("Respuesta de audio inválida")
    return r.content


AUDIO_CACHE_SECONDS = 600
AUDIO_CACHE_ITEMS = 20


def audio_response(data: bytes, range_header: str) -> Response:
    """
    Responde con soporte de rangos (206). Sin esto el navegador no puede saltar
    dentro del audio y Safari en iPhone puede negarse a reproducirlo.
    """
    total = len(data)
    headers = {"Accept-Ranges": "bytes"}
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
    if not match or match.group(1) == match.group(2) == "":
        return Response(content=data, media_type="audio/mpeg", headers=headers)
    first, last = match.groups()
    if first:
        start, end = int(first), min(int(last) if last else total - 1, total - 1)
    else:  # "bytes=-500": los últimos 500
        start, end = max(total - int(last), 0), total - 1
    if start >= total or start > end:
        return Response(status_code=416, headers={"Content-Range": f"bytes */{total}"})
    headers["Content-Range"] = f"bytes {start}-{end}/{total}"
    return Response(content=data[start:end + 1], status_code=206,
                    media_type="audio/mpeg", headers=headers)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=1, max_length=200)


class InviteIn(BaseModel):
    token: str = Field(min_length=1, max_length=100)


class RegisterIn(InviteIn):
    name: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=8, max_length=200)
    birthday: Optional[date] = None
    anniversary: Optional[date] = None
    about: str = Field(default="", max_length=500)


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=100)


class PushSubscriptionIn(BaseModel):
    endpoint: str = Field(min_length=1, max_length=1000)
    keys: PushKeys


class PushEndpointIn(BaseModel):
    endpoint: str = Field(min_length=1, max_length=1000)


class NoteIn(BaseModel):
    kind: NoteKind
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=5000)
    author: str = Field(default="", max_length=60)
    song_id: Optional[str] = Field(default=None, max_length=40)
    song_start_seconds: Optional[int] = Field(default=None, ge=0, le=36000)
    highlighted_line: Optional[str] = Field(default=None, max_length=300)
    unlock_at: Optional[datetime] = None
    event_date: Optional[date] = None
    clip_seconds: Optional[int] = Field(default=None, ge=0, le=30)
    youtube_id: Optional[str] = Field(default=None, max_length=11)
    attachment_ids: List[str] = Field(default_factory=list, max_length=10)


def _note_json(view: NoteView) -> dict:
    n = view.note
    return {
        "id": n.id, "kind": n.kind.value, "title": n.title, "body": n.body,
        "author": n.author, "song_id": n.song_id,
        "song_start_seconds": n.song_start_seconds,
        "highlighted_line": n.highlighted_line,
        "unlock_at": n.unlock_at.isoformat() if n.unlock_at else None,
        "attachment_ids": list(n.attachment_ids),
        "event_date": n.event_date.isoformat() if n.event_date else None,
        "created_at": n.created_at.isoformat(),
        "clip_seconds": n.clip_seconds,
        "youtube_id": n.youtube_id or None,
        "locked": view.locked,
    }


def create_app(
    songs: Optional[SongRepository] = None,
    lyrics: Optional[LyricRepository] = None,
    notes_uc: Optional[ManageNotesUseCase] = None,
    config: Optional[StorageConfig] = None,
    fetch_audio: Callable[[str], bytes] = download_preview,
    state: Optional[StateRepository] = None,
    youtube: Optional[YouTubeClient] = None,
    push_sender: Callable[[dict, dict, str], bool] = send_push,
) -> FastAPI:
    config = config or StorageConfig.from_env()

    if songs is None:
        from src.infrastructure.api.deezer_client import DeezerClient
        songs = DeezerClient()
    if lyrics is None:
        from src.infrastructure.api.composite_lyrics import CompositeLyricRepository
        from src.infrastructure.api.lrclib_client import LrclibClient
        from src.infrastructure.api.lyrics_ovh_client import LyricsOvhClient
        lyrics = CompositeLyricRepository([LrclibClient(), LyricsOvhClient()])
    if notes_uc is None:
        from src.infrastructure.storage.factory import build_storage
        from src.infrastructure.storage.image_sanitizer import sanitize_image
        note_repo, media = build_storage(config)
        notes_uc = ManageNotesUseCase(note_repo, media, sanitizer=sanitize_image)

    if state is None:
        from src.infrastructure.storage.factory import build_state
        state = build_state(config)
    accounts = ManageAccountsUseCase(state, reserved_name=config.admin_user)

    if youtube is None and config.youtube_api_key:
        youtube = YouTubeClient(config.youtube_api_key)

    notifications = ManageNotificationsUseCase(state, push_sender, generate_keys)

    sync = LyricsSyncService()
    production = bool(config.web_dir)
    # En producción no se publica la documentación interactiva de la API.
    app = FastAPI(title="Macami API", version="0.1.0",
                  docs_url=None if production else "/docs", redoc_url=None,
                  openapi_url=None if production else "/openapi.json")
    traffic = RateLimiter(REQUESTS_PER_MINUTE, 60)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(config.cors_origins),
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        client = request.client.host if request.client else "desconocido"
        if request.url.path.startswith("/api") and request.url.path != "/api/health":
            if traffic.blocked(client):
                return JSONResponse({"detail": "Demasiadas peticiones"}, status_code=429)
            traffic.record(client)
        response = await call_next(request)
        if production:
            response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.url.path.startswith(("/api/notes", "/api/media", "/api/auth", "/api/invites",
                                        "/api/register", "/api/profile", "/api/push")):
            response.headers["Cache-Control"] = "no-store"
        return response

    auth = AuthService(config.admin_password, config.session_secret, config.admin_user)
    limiter = RateLimiter(5, 900)
    # Tope global: protege aunque alguien falsee su dirección de origen.
    all_failures = RateLimiter(30, 900)
    not_configured = "En el servidor falta MACAMI_ADMIN_PASSWORD (mínimo 8 caracteres)"

    @app.exception_handler(requests.RequestException)
    async def storage_unavailable(request: Request, exc: requests.RequestException):
        target = urlparse(getattr(exc.request, "url", "") or "").hostname or ""
        if target.endswith("deezer.com"):
            return JSONResponse({"detail": "No se pudo consultar las canciones."}, status_code=502)
        detail = explain_error(exc)
        logger.warning("Fallo de almacenamiento en %s: %s", request.url.path, detail)
        return JSONResponse({"detail": detail}, status_code=503)

    def require_user(request: Request) -> str:
        if not auth.enabled:
            raise HTTPException(503, not_configured)
        header = request.headers.get("Authorization", "")
        role = (auth.role_of(header[7:], accounts.password_fingerprint)
                if header.startswith("Bearer ") else None)
        if not role:
            raise HTTPException(401, "Inicia sesión de nuevo")
        return role

    def require_admin(role: str = Depends(require_user)) -> str:
        if role != ADMIN:
            raise HTTPException(403, "Solo quien administra puede hacer esto")
        return role

    def throttle(request: Request) -> str:
        if not auth.enabled:
            raise HTTPException(503, not_configured)
        client = request.client.host if request.client else "desconocido"
        if limiter.blocked(client) or all_failures.blocked("todos"):
            raise HTTPException(429, "Demasiados intentos. Espera 15 minutos.")
        return client

    def failed(client: str) -> None:
        limiter.record(client)
        all_failures.record("todos")

    @app.post("/api/auth/login")
    def login(payload: LoginIn, client: str = Depends(throttle)):
        if normalize_name(payload.username) == normalize_name(config.admin_user):
            if auth.check_admin(payload.password):
                limiter.reset(client)
                return {"token": auth.issue(ADMIN), "role": ADMIN}
        elif accounts.check_login(payload.username, payload.password):
            limiter.reset(client)
            return {"token": auth.issue(VIEWER, accounts.password_fingerprint()), "role": VIEWER}
        failed(client)
        raise HTTPException(401, "Usuario o contraseña incorrectos")

    @app.get("/api/youtube/search", dependencies=[Depends(require_user)])
    def search_youtube(q: str = Query(min_length=1, max_length=100)):
        if youtube is None:
            raise HTTPException(501, "La búsqueda de YouTube no está configurada")
        try:
            return youtube.search(q)
        except YouTubeUnavailable as exc:
            raise HTTPException(502, str(exc))

    # ---------- Avisos al celular ----------

    @app.get("/api/push/key", dependencies=[Depends(require_user)])
    def push_key():
        return {"publicKey": notifications.public_key()}

    @app.post("/api/push/subscribe", status_code=204)
    def push_subscribe(payload: PushSubscriptionIn, role: str = Depends(require_user)):
        if role != VIEWER:
            raise HTTPException(403, "Los avisos son para tu pareja")
        try:
            notifications.subscribe(payload.endpoint, payload.keys.p256dh, payload.keys.auth)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        return Response(status_code=204)

    @app.post("/api/push/unsubscribe", status_code=204, dependencies=[Depends(require_user)])
    def push_unsubscribe(payload: PushEndpointIn):
        notifications.unsubscribe(payload.endpoint)
        return Response(status_code=204)

    @app.get("/api/push/status", dependencies=[Depends(require_admin)])
    def push_status():
        return {"devices": notifications.count()}

    @app.post("/api/push/test", dependencies=[Depends(require_admin)])
    def push_test():
        results = notifications.deliver("Aviso de prueba: tienes algo especial 💗")
        return {"sent": sum(1 for r in results if r["ok"]), "results": results}

    def announce(kind: NoteKind) -> None:
        try:
            notifications.notify_new_note(kind)
        except Exception:  # un aviso fallido nunca impide guardar la carta
            logger.warning("No se pudo avisar de una nota nueva")

    # ---------- Invitación y registro de la pareja ----------

    @app.post("/api/invites", status_code=201, dependencies=[Depends(require_admin)])
    def create_invite():
        token, expires = accounts.create_invite()
        return {"token": token, "expires": expires}

    @app.post("/api/invites/check")
    def check_invite(payload: InviteIn, client: str = Depends(throttle)):
        if not accounts.invite_valid(payload.token):
            failed(client)
            raise HTTPException(404, "Esta invitación ya no es válida. Pide una nueva.")
        return {"valid": True}

    @app.post("/api/register", status_code=201)
    def register(payload: RegisterIn, client: str = Depends(throttle)):
        try:
            profile = accounts.register(**payload.model_dump())
            notifications.forget_all()  # cuenta nueva: sin dispositivos anteriores
        except PermissionError as exc:
            failed(client)
            raise HTTPException(403, str(exc))
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        token = auth.issue(VIEWER, accounts.password_fingerprint())
        return {"token": token, "role": VIEWER, "name": profile["name"]}

    @app.get("/api/profile", dependencies=[Depends(require_user)])
    def get_profile():
        return {"partner": accounts.profile()}

    @app.delete("/api/partner", status_code=204, dependencies=[Depends(require_admin)])
    def remove_partner():
        accounts.remove_partner()
        notifications.forget_all()
        return Response(status_code=204)

    # ---------- Público (metadatos de canciones) ----------

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/keepalive")
    def keepalive():
        """Para un visitador externo: despierta el servidor y cuenta como actividad
        en la base de datos (el plan gratuito de Supabase pausa los proyectos sin uso)."""
        try:
            state.get("keepalive")
        except Exception:
            logger.warning("keepalive: no se pudo consultar la base de datos")
            raise HTTPException(503, "No disponible")
        return {"ok": True}

    @app.get("/api/songs/search")
    def search_songs(q: str = Query(min_length=1, max_length=100),
                     limit: int = Query(10, ge=1, le=25)):
        return [asdict(s) for s in songs.search(q, limit)]

    @app.get("/api/songs/chart")
    def chart(limit: int = Query(10, ge=1, le=25)):
        return [asdict(s) for s in songs.get_chart(limit=limit)]

    @app.get("/api/songs/{song_id}")
    def get_song(song_id: str):
        song = songs.get_by_id(song_id)
        if not song:
            raise HTTPException(404, "Canción no encontrada")
        return asdict(song)

    audio_cache: dict = {}

    @app.get("/api/songs/{song_id}/audio")
    def get_audio(song_id: str, request: Request):
        """Proxy del preview: la URL de Deezer caduca y se pide fresca cada vez."""
        cached = audio_cache.get(song_id)
        if cached and time.monotonic() - cached[0] < AUDIO_CACHE_SECONDS:
            data = cached[1]
        else:
            song = songs.get_by_id(song_id)
            if not song or not song.preview_url:
                raise HTTPException(404, "Preview no disponible")
            try:
                data = fetch_audio(song.preview_url)
            except (requests.RequestException, ValueError):
                raise HTTPException(502, "No se pudo obtener el audio")
            while len(audio_cache) >= AUDIO_CACHE_ITEMS:
                audio_cache.pop(next(iter(audio_cache)), None)
            audio_cache[song_id] = (time.monotonic(), data)
        return audio_response(data, request.headers.get("Range", ""))

    @app.get("/api/songs/{song_id}/lyrics")
    def get_lyrics(song_id: str, estimate: bool = False,
                   preview_seconds: int = Query(PREVIEW_SECONDS, ge=1, le=600)):
        song = songs.get_by_id(song_id)
        if not song:
            raise HTTPException(404, "Canción no encontrada")
        found = lyrics.get_lyrics(song.artist, song.title)
        if not found or not found.lines:
            raise HTTPException(404, "Letra no disponible")
        if estimate and not found.is_synced():
            text = "\n".join(l.text for l in found.lines)
            estimated = sync.estimate_synced_lyrics(text, preview_seconds)
            found = Lyrics(song_id=found.song_id, lines=estimated.lines,
                           source=f"{found.source}+estimated")
        return {
            "song_id": song_id,
            "source": found.source,
            "synced": found.is_synced() or found.source.endswith("+estimated"),
            "lines": [{"t": l.timestamp_seconds, "text": l.text} for l in found.lines],
        }

    # ---------- Privado (notas e imágenes) ----------

    def note_fields(payload: NoteIn) -> dict:
        data = payload.model_dump()
        data["attachment_ids"] = tuple(data["attachment_ids"])
        return data

    @app.post("/api/notes", status_code=201, dependencies=[Depends(require_admin)])
    def create_note(payload: NoteIn, tasks: BackgroundTasks):
        try:
            note = notes_uc.create_note(**note_fields(payload))
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        tasks.add_task(announce, note.kind)
        return _note_json(NoteView(note=note, locked=note.is_locked()))

    @app.put("/api/notes/{note_id}", dependencies=[Depends(require_admin)])
    def update_note(note_id: str, payload: NoteIn):
        try:
            note = notes_uc.update_note(note_id, **note_fields(payload))
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        if not note:
            raise HTTPException(404, "Nota no encontrada")
        return _note_json(NoteView(note=note, locked=note.is_locked()))

    @app.get("/api/notes")
    def list_notes(kind: Optional[NoteKind] = None, role: str = Depends(require_user)):
        return [_note_json(v) for v in notes_uc.list_notes(kind, reveal=role == ADMIN)]

    @app.get("/api/notes/{note_id}")
    def get_note(note_id: str, role: str = Depends(require_user)):
        view = notes_uc.get_note(note_id, reveal=role == ADMIN)
        if not view:
            raise HTTPException(404, "Nota no encontrada")
        return _note_json(view)

    @app.delete("/api/notes/{note_id}", status_code=204,
                dependencies=[Depends(require_admin)])
    def delete_note(note_id: str):
        if not notes_uc.delete_note(note_id):
            raise HTTPException(404, "Nota no encontrada")
        return Response(status_code=204)

    @app.post("/api/media", status_code=201, dependencies=[Depends(require_admin)])
    async def upload_media(request: Request):
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > MAX_IMAGE_BYTES:
            raise HTTPException(413, "Imagen demasiado grande (máx. 5 MB)")
        data = await request.body()
        try:
            asset = notes_uc.upload_image(data)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        return {"id": asset.id, "content_type": asset.content_type,
                "size_bytes": asset.size_bytes}

    @app.get("/api/media/{asset_id}", dependencies=[Depends(require_user)])
    def get_media(asset_id: str):
        media = notes_uc.media
        url = media.signed_url(asset_id)
        if url:
            return {"url": url, "expires_in": 300}
        found = media.read(asset_id)
        if not found:
            raise HTTPException(404, "Imagen no encontrada")
        data, mime = found
        return Response(content=data, media_type=mime)

    # La web compilada va al final para no tapar las rutas /api.
    if production and Path(config.web_dir).is_dir():
        app.mount("/", StaticFiles(directory=config.web_dir, html=True), name="web")

    return app
