import base64
from dataclasses import replace
from typing import List, Optional

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from src.application.use_cases.manage_accounts import INVITE_SECONDS, ManageAccountsUseCase  # noqa: E402
from src.application.use_cases.manage_notes import ManageNotesUseCase  # noqa: E402
from src.domain.entities.song import LyricLine, Lyrics, Song  # noqa: E402
from src.domain.repositories.lyric_repository import LyricRepository  # noqa: E402
from src.domain.repositories.song_repository import SongRepository  # noqa: E402
from src.domain.repositories.state_repository import StateRepository  # noqa: E402
from src.infrastructure.api.youtube_client import YouTubeClient  # noqa: E402
from src.infrastructure.config.storage_config import StorageConfig  # noqa: E402
from src.infrastructure.security.auth import SESSION_SECONDS, AuthService  # noqa: E402
from src.infrastructure.storage.local_media_storage import LocalMediaStorage  # noqa: E402
from src.infrastructure.storage.sqlite_note_repository import SqliteNoteRepository  # noqa: E402
from src.interface_adapters.http.app import create_app, download_preview  # noqa: E402

ADMIN_PWD = "admin-de-prueba"
VIEWER_PWD = "viewer-de-prueba"
CONFIG = StorageConfig(admin_password=ADMIN_PWD, session_secret="secreto-de-prueba")
AUTH: dict = {}


class MemoryState(StateRepository):
    def __init__(self):
        self.data: dict = {}

    def get(self, key):
        return self.data.get(key)

    def put(self, key, value):
        self.data[key] = value

    def delete(self, key):
        self.data.pop(key, None)


def bearer(client, password: str, username: str = "admin") -> dict:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    return {"Authorization": f"Bearer {r.json()['token']}"}


def invite(client) -> str:
    return client.post("/api/invites", headers=AUTH).json()["token"]


def partner(client, name: str = "Ana") -> dict:
    r = client.post("/api/register", json={
        "token": invite(client), "name": name, "password": VIEWER_PWD})
    return {"Authorization": f"Bearer {r.json()['token']}"}
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
SONG = Song(id="1", title="Cancion Demo", artist="Artista Demo", album="Album",
            duration_seconds=180, preview_url="http://example.com/p.mp3")


class FakeSongs(SongRepository):
    def search(self, query: str, limit: int = 10) -> List[Song]:
        return [SONG]

    def get_by_id(self, song_id: str) -> Optional[Song]:
        return SONG if song_id == "1" else None

    def get_chart(self, genre: str = "all", limit: int = 10) -> List[Song]:
        return [SONG]


class FakeLyrics(LyricRepository):
    def get_lyrics(self, artist: str, title: str) -> Optional[Lyrics]:
        return Lyrics(song_id="1", source="fake", lines=[
            LyricLine(0.0, "uno"), LyricLine(0.0, "dos"), LyricLine(0.0, "tres")])

    def search_by_lyric(self, lyric_snippet: str) -> list:
        return []


def make_client(tmp_path, config: StorageConfig = CONFIG) -> TestClient:
    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    client = TestClient(create_app(FakeSongs(), FakeLyrics(), uc, config,
                                   state=MemoryState()))
    if config.admin_password:
        AUTH.update(bearer(client, ADMIN_PWD))
    return client


def test_public_song_endpoints(tmp_path):
    c = make_client(tmp_path)
    assert c.get("/api/health").json() == {"status": "ok"}
    assert c.get("/api/songs/search", params={"q": "demo"}).json()[0]["id"] == "1"
    assert c.get("/api/songs/999").status_code == 404


def test_lyrics_estimate_distributes_over_preview(tmp_path):
    c = make_client(tmp_path)
    plain = c.get("/api/songs/1/lyrics").json()
    assert plain["synced"] is False
    est = c.get("/api/songs/1/lyrics", params={"estimate": True,
                                               "preview_seconds": 30}).json()
    assert est["synced"] is True
    assert [l["t"] for l in est["lines"]] == [0.0, 10.0, 20.0]


def test_private_endpoints_require_token(tmp_path):
    c = make_client(tmp_path)
    assert c.get("/api/notes").status_code == 401
    assert c.get("/api/notes", headers={"Authorization": "Bearer mal"}).status_code == 401
    assert c.get("/api/notes", headers=AUTH).status_code == 200


def test_private_api_disabled_without_configured_token(tmp_path):
    c = make_client(tmp_path, StorageConfig())
    assert c.get("/api/notes", headers=AUTH).status_code == 503


def test_note_lifecycle_and_locked_letter(tmp_path):
    c = make_client(tmp_path)
    ok = c.post("/api/notes", headers=AUTH, json={
        "kind": "dedication", "title": "Para ti", "body": "hola", "song_id": "1"})
    assert ok.status_code == 201
    assert ok.headers["cache-control"] == "no-store"

    locked = c.post("/api/notes", headers=AUTH, json={
        "kind": "open_when", "title": "Cuando me extrañes", "body": "secreto",
        "unlock_at": "2999-01-01T00:00:00Z"}).json()
    assert locked["locked"] is True and locked["body"] == "secreto"  # el autor ve lo que escribió

    mine = {n["id"]: n for n in c.get("/api/notes", headers=AUTH).json()}
    assert mine[locked["id"]]["body"] == "secreto"  # quien administra la ve
    her = partner(c)
    listed = {n["id"]: n for n in c.get("/api/notes", headers=her).json()}
    assert listed[locked["id"]]["locked"] is True
    assert listed[locked["id"]]["body"] == ""

    assert c.delete(f"/api/notes/{ok.json()['id']}", headers=AUTH).status_code == 204
    assert c.get(f"/api/notes/{ok.json()['id']}", headers=AUTH).status_code == 404


def test_invalid_note_is_rejected(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/notes", headers=AUTH, json={"kind": "dedication", "title": ""})
    assert r.status_code == 422


def test_media_upload_validates_content(tmp_path):
    c = make_client(tmp_path)
    bad = c.post("/api/media", headers=AUTH, content=b"<html>no soy imagen</html>")
    assert bad.status_code == 422

    good = c.post("/api/media", headers=AUTH, content=PNG)
    assert good.status_code == 201
    asset_id = good.json()["id"]
    got = c.get(f"/api/media/{asset_id}", headers=AUTH)
    assert got.status_code == 200 and got.content == PNG
    assert c.get(f"/api/media/{asset_id}").status_code == 401
    assert c.get("/api/media/..%2Fsecreto", headers=AUTH).status_code == 404


def test_deleting_note_removes_its_images(tmp_path):
    c = make_client(tmp_path)
    asset_id = c.post("/api/media", headers=AUTH, content=PNG).json()["id"]
    note = c.post("/api/notes", headers=AUTH, json={
        "kind": "moment", "title": "Foto", "attachment_ids": [asset_id]}).json()
    c.delete(f"/api/notes/{note['id']}", headers=AUTH)
    assert c.get(f"/api/media/{asset_id}", headers=AUTH).status_code == 404


def test_audio_proxy_and_event_date(tmp_path):
    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc,
                              CONFIG, fetch_audio=lambda url: b"ID3audio", state=MemoryState()))
    AUTH.update(bearer(c, ADMIN_PWD))
    assert c.get("/api/songs/1/audio").content == b"ID3audio"
    assert c.get("/api/songs/2/audio").status_code == 404
    note = c.post("/api/notes", headers=AUTH, json={
        "kind": "moment", "title": "Dia", "event_date": "2025-02-14"}).json()
    assert c.get(f"/api/notes/{note['id']}", headers=AUTH).json()["event_date"] == "2025-02-14"


@pytest.mark.parametrize("url", ["http://cdn.dzcdn.net/a.mp3", "https://example.com/a.mp3",
                                 "https://dzcdn.net.example.com/a.mp3"])
def test_audio_download_rejects_foreign_hosts(url):
    with pytest.raises(ValueError):
        download_preview(url)


def test_admin_login_is_the_default_user(tmp_path):
    c = make_client(tmp_path)
    ok = c.post("/api/auth/login", json={"username": " Admin ", "password": ADMIN_PWD})
    assert ok.json()["role"] == "admin"
    assert c.post("/api/auth/login",
                  json={"username": "admin", "password": "otra-cosa"}).status_code == 401
    assert c.post("/api/auth/login",
                  json={"username": "Ana", "password": VIEWER_PWD}).status_code == 401


def test_partner_registers_with_invite_and_then_logs_in(tmp_path):
    c = make_client(tmp_path)
    token = invite(c)
    assert c.post("/api/invites/check", json={"token": token}).status_code == 200
    created = c.post("/api/register", json={
        "token": token, "name": "Ána María", "password": VIEWER_PWD,
        "birthday": "1999-05-02", "anniversary": "2024-02-14", "about": "Me gusta el rosa"})
    assert created.status_code == 201 and created.json()["role"] == "viewer"

    again = c.post("/api/register", json={"token": token, "name": "Otra", "password": VIEWER_PWD})
    assert again.status_code == 403  # un solo uso

    login = c.post("/api/auth/login", json={"username": "ana maria", "password": VIEWER_PWD})
    assert login.json()["role"] == "viewer"
    profile = c.get("/api/profile", headers=AUTH).json()["partner"]
    assert profile["birthday"] == "1999-05-02" and profile["about"] == "Me gusta el rosa"
    assert "password_hash" not in profile and "salt" not in profile


def test_register_rules(tmp_path):
    c = make_client(tmp_path)
    token = invite(c)
    base = {"token": token, "name": "Ana", "password": VIEWER_PWD}
    assert c.post("/api/register", json={**base, "password": "corta"}).status_code == 422
    assert c.post("/api/register", json={**base, "name": "ADMIN"}).status_code == 422
    assert c.post("/api/register", json={**base, "token": "inventada"}).status_code == 403
    assert c.post("/api/register", json=base).status_code == 201


def test_only_admin_invites_and_can_remove_the_account(tmp_path):
    c = make_client(tmp_path)
    assert c.post("/api/invites").status_code == 401
    her = partner(c)
    assert c.post("/api/invites", headers=her).status_code == 403
    assert c.delete("/api/partner", headers=her).status_code == 403
    assert c.delete("/api/partner", headers=AUTH).status_code == 204
    assert c.get("/api/notes", headers=her).status_code == 401


def test_invite_expires():
    now = [1000.0]
    accounts = ManageAccountsUseCase(MemoryState(), clock=lambda: now[0])
    token, _ = accounts.create_invite()
    assert accounts.invite_valid(token)
    now[0] += INVITE_SECONDS + 1
    assert not accounts.invite_valid(token)


def test_viewer_can_only_read(tmp_path):
    c = make_client(tmp_path)
    note = c.post("/api/notes", headers=AUTH, json={"kind": "moment", "title": "Hola"}).json()
    her = partner(c)
    assert c.get("/api/notes", headers=her).status_code == 200
    body = {"kind": "moment", "title": "Cambiado"}
    assert c.post("/api/notes", headers=her, json=body).status_code == 403
    assert c.put(f"/api/notes/{note['id']}", headers=her, json=body).status_code == 403
    assert c.delete(f"/api/notes/{note['id']}", headers=her).status_code == 403
    assert c.post("/api/media", headers=her, content=PNG).status_code == 403


def test_admin_edits_and_replaced_photo_is_removed(tmp_path):
    c = make_client(tmp_path)
    old = c.post("/api/media", headers=AUTH, content=PNG).json()["id"]
    new = c.post("/api/media", headers=AUTH, content=PNG).json()["id"]
    note = c.post("/api/notes", headers=AUTH, json={
        "kind": "moment", "title": "Antes", "attachment_ids": [old]}).json()
    edited = c.put(f"/api/notes/{note['id']}", headers=AUTH, json={
        "kind": "moment", "title": "Después", "attachment_ids": [new]})
    assert edited.status_code == 200
    assert edited.json()["title"] == "Después"
    assert edited.json()["created_at"] == note["created_at"]
    assert c.get(f"/api/media/{old}", headers=AUTH).status_code == 404
    assert c.get(f"/api/media/{new}", headers=AUTH).status_code == 200
    missing = c.put("/api/notes/no-existe", headers=AUTH, json={"kind": "moment", "title": "x"})
    assert missing.status_code == 404


def test_login_is_blocked_after_repeated_failures(tmp_path):
    c = make_client(tmp_path)
    for _ in range(5):
        c.post("/api/auth/login", json={"username": "admin", "password": "mala-clave"})
    assert c.post("/api/auth/login", json={"username": "admin", "password": ADMIN_PWD}).status_code == 429


def test_forged_expired_and_revoked_tokens_are_rejected():
    now = [1000.0]
    auth = AuthService(ADMIN_PWD, "s", clock=lambda: now[0])
    token = auth.issue("viewer", "huella-1")
    assert auth.role_of(token, lambda: "huella-1") == "viewer"
    signature = token.split(".")[1]
    admin_payload = auth.issue("admin").split(".")[0]
    assert auth.role_of(f"{admin_payload}.{signature}", lambda: "huella-1") is None
    assert auth.role_of("basura") is None
    assert auth.role_of(token, lambda: "huella-2") is None  # cambió la contraseña
    assert auth.role_of(token, lambda: None) is None        # cuenta eliminada
    now[0] += SESSION_SECONDS + 1
    assert auth.role_of(token, lambda: "huella-1") is None


def test_weak_admin_password_disables_login():
    assert not AuthService("corta").enabled


def test_production_serves_web_with_security_headers(tmp_path):
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("<h1>Macami</h1>", encoding="utf-8")
    c = make_client(tmp_path, replace(CONFIG, web_dir=str(web)))
    home = c.get("/")
    assert home.status_code == 200 and "Macami" in home.text
    assert "default-src 'self'" in home.headers["content-security-policy"]
    assert c.get("/api/health").json() == {"status": "ok"}
    assert c.get("/docs").status_code == 404
    assert c.get("/..%2Ft.db").status_code == 404


def test_login_global_cap_resists_changing_origin(tmp_path):
    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    app = create_app(FakeSongs(), FakeLyrics(), uc, CONFIG, state=MemoryState())
    for i in range(30):
        TestClient(app, client=(f"10.0.0.{i}", 1)).post("/api/auth/login", json={"username": "admin", "password": "mala"})
    r = TestClient(app, client=("10.9.9.9", 1)).post("/api/auth/login", json={"username": "admin", "password": ADMIN_PWD})
    assert r.status_code == 429


def test_general_rate_limit(tmp_path):
    c = make_client(tmp_path)
    codes = [c.get("/api/songs/1").status_code for _ in range(310)]
    assert codes[0] == 200 and codes[-1] == 429


def test_clip_length_is_saved_and_validated(tmp_path):
    c = make_client(tmp_path)
    base = {"kind": "dedication", "title": "Fragmento", "song_id": "1"}
    ok = c.post("/api/notes", headers=AUTH, json={**base, "clip_seconds": 15, "song_start_seconds": 5})
    assert ok.status_code == 201
    assert c.get(f"/api/notes/{ok.json()['id']}", headers=AUTH).json()["clip_seconds"] == 15
    assert c.post("/api/notes", headers=AUTH, json={**base, "clip_seconds": 17}).status_code == 422
    assert c.post("/api/notes", headers=AUTH, json={**base, "clip_seconds": 60}).status_code == 422


@pytest.mark.parametrize("header,status,body,content_range", [
    ("bytes=0-1", 206, b"ID", "bytes 0-1/8"),
    ("bytes=3-", 206, b"audio", "bytes 3-7/8"),
    ("bytes=-3", 206, b"dio", "bytes 5-7/8"),
    ("bytes=3-999", 206, b"audio", "bytes 3-7/8"),
    ("bytes=20-", 416, b"", "bytes */8"),
    ("basura", 200, b"ID3audio", None),
])
def test_audio_supports_ranges(tmp_path, header, status, body, content_range):
    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc, CONFIG,
                              fetch_audio=lambda url: b"ID3audio", state=MemoryState()))
    r = c.get("/api/songs/1/audio", headers={"Range": header})
    assert (r.status_code, r.content) == (status, body)
    assert r.headers.get("content-range") == content_range


def test_youtube_song_is_saved_validated_and_hidden_while_locked(tmp_path):
    c = make_client(tmp_path)
    body = {"kind": "open_when", "title": "Video", "youtube_id": "M7lc1UVf-VE",
            "song_start_seconds": 95, "clip_seconds": 0, "unlock_at": "2999-01-01T00:00:00Z"}
    created = c.post("/api/notes", headers=AUTH, json=body)
    assert created.status_code == 201
    note_id = created.json()["id"]
    mine = c.get(f"/api/notes/{note_id}", headers=AUTH).json()
    assert (mine["youtube_id"], mine["song_start_seconds"], mine["clip_seconds"]) == ("M7lc1UVf-VE", 95, 0)
    assert c.get(f"/api/notes/{note_id}", headers=partner(c)).json()["youtube_id"] is None

    bad = {**body, "youtube_id": "<script>xxx"}
    assert c.post("/api/notes", headers=AUTH, json=bad).status_code == 422
    removed = c.put(f"/api/notes/{note_id}", headers=AUTH, json={**body, "youtube_id": ""})
    assert removed.json()["youtube_id"] is None


class FakeYouTubeResponse:
    def __init__(self, status_code=200, body=None, text=""):
        self.status_code, self._body, self.text = status_code, body or {}, text

    def json(self):
        return self._body


def youtube_client(response):
    client = YouTubeClient("clave-de-prueba")
    calls = []

    def fake_get(url, params, headers, timeout):
        calls.append((url, params, headers))
        return response

    client._session.get = fake_get
    return client, calls


def app_with_youtube(tmp_path, youtube):
    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc, CONFIG,
                              state=MemoryState(), youtube=youtube))
    return c, bearer(c, ADMIN_PWD)


def test_youtube_search_needs_login_and_hides_the_key(tmp_path):
    body = {"items": [{"id": {"videoId": "M7lc1UVf-VE"}, "snippet": {
        "title": "Rock &amp; amor", "channelTitle": "Artista - Topic",
        "thumbnails": {"default": {"url": "https://i.ytimg.com/vi/x/default.jpg"}}}}]}
    youtube, calls = youtube_client(FakeYouTubeResponse(body=body))
    c, auth = app_with_youtube(tmp_path, youtube)
    assert c.get("/api/youtube/search", params={"q": "amor"}).status_code == 401
    first = c.get("/api/youtube/search", params={"q": "Amor"}, headers=auth).json()
    assert first == [{"id": "M7lc1UVf-VE", "title": "Rock & amor", "channel": "Artista",
                      "thumbnail": "https://i.ytimg.com/vi/x/default.jpg"}]
    c.get("/api/youtube/search", params={"q": "  amor "}, headers=auth)
    assert len(calls) == 1  # la repetida sale de la caché y no gasta cuota
    url, params, headers = calls[0]
    assert "clave-de-prueba" not in url + str(params)
    assert headers["X-goog-api-key"] == "clave-de-prueba"


@pytest.mark.parametrize("status,text,expected", [
    (403, "quotaExceeded", "mañana"), (400, "API key not valid", "MACAMI_YOUTUBE_API_KEY"),
    (500, "", "error 500"),
])
def test_youtube_errors_are_explained(tmp_path, status, text, expected):
    youtube, _ = youtube_client(FakeYouTubeResponse(status_code=status, text=text))
    c, auth = app_with_youtube(tmp_path, youtube)
    r = c.get("/api/youtube/search", params={"q": "x"}, headers=auth)
    assert r.status_code == 502 and expected in r.json()["detail"]


def test_youtube_search_without_key(tmp_path):
    c, auth = app_with_youtube(tmp_path, None)
    assert c.get("/api/youtube/search", params={"q": "x"}, headers=auth).status_code == 501


DEVICE = {"endpoint": "https://fcm.googleapis.com/fcm/send/abc",
          "keys": {"p256dh": "clave", "auth": "auth"}}


def app_with_push(tmp_path, result=True):
    sent = []

    def sender(device, payload, private):
        sent.append((device["endpoint"], payload, private))
        return result

    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc, CONFIG,
                              state=MemoryState(), push_sender=sender))
    AUTH.update(bearer(c, ADMIN_PWD))
    return c, sent


def test_new_note_notifies_partner_without_leaking_content(tmp_path):
    c, sent = app_with_push(tmp_path)
    her = partner(c)
    assert c.post("/api/push/subscribe", headers=her, json=DEVICE).status_code == 204
    assert c.get("/api/push/status", headers=AUTH).json() == {"devices": 1}
    note = c.post("/api/notes", headers=AUTH, json={
        "kind": "dedication", "title": "Titulo secreto", "body": "mensaje secreto"}).json()
    assert len(sent) == 1
    assert "secreto" not in str(sent[0][1])
    c.put(f"/api/notes/{note['id']}", headers=AUTH, json={"kind": "dedication", "title": "Otro"})
    assert len(sent) == 1  # editar no vuelve a avisar


def test_push_permissions_and_endpoint_validation(tmp_path):
    c, _ = app_with_push(tmp_path)
    her = partner(c)
    assert c.post("/api/push/subscribe", headers=AUTH, json=DEVICE).status_code == 403
    assert c.get("/api/push/status", headers=her).status_code == 403
    assert c.post("/api/push/test", headers=her).status_code == 403
    for url in ("https://example.com/x", "http://fcm.googleapis.com/x",
                "https://fcm.googleapis.com.evil.test/x", "https://127.0.0.1/x"):
        bad = {**DEVICE, "endpoint": url}
        assert c.post("/api/push/subscribe", headers=her, json=bad).status_code == 422


def test_dead_devices_and_removed_account_are_forgotten(tmp_path):
    c, _ = app_with_push(tmp_path, result=False)
    her = partner(c)
    c.post("/api/push/subscribe", headers=her, json=DEVICE)
    report = c.post("/api/push/test", headers=AUTH).json()
    assert report["sent"] == 0 and "dio de baja" in report["results"][0]["detail"]
    assert c.get("/api/push/status", headers=AUTH).json() == {"devices": 0}
    c.post("/api/push/subscribe", headers=her, json=DEVICE)
    c.delete("/api/partner", headers=AUTH)
    assert c.get("/api/push/status", headers=AUTH).json() == {"devices": 0}


def test_real_webpush_encrypts_and_signs():
    pytest.importorskip("pywebpush")
    from src.infrastructure.push.webpush_sender import generate_keys, send_push

    private, public = generate_keys()
    _, device_key = generate_keys()  # clave pública del "navegador"
    calls = []

    class Response:
        status_code, text, headers, reason = 201, "", {}, "ok"

    class Session:
        def post(self, url, data=None, headers=None, **kwargs):
            calls.append((url, data, headers))
            return Response()

    device = {"endpoint": "https://fcm.googleapis.com/fcm/send/abc",
              "keys": {"p256dh": device_key,
                       "auth": base64.urlsafe_b64encode(b"0123456789abcdef").decode()}}
    assert send_push(device, {"body": "hola"}, private, session=Session())
    url, data, headers = calls[0]
    assert b"hola" not in data  # va cifrado de extremo a extremo
    assert public in str(headers) and private not in str(headers)
    assert {k.lower(): v for k, v in headers.items()}["urgency"] == "high"

    Response.status_code = 410
    assert send_push(device, {"body": "hola"}, private, session=Session()) is False


@pytest.mark.parametrize("url,allowed", [
    ("https://fcm.googleapis.com/fcm/send/a", True),
    ("https://jmt17.google.com/fcm/send/a", True),
    ("https://web.push.apple.com/a", True),
    ("https://google.com.evil.test/a", False),
    ("https://evilgoogle.com/a", False),
])
def test_known_push_services(url, allowed):
    from src.application.use_cases.manage_notifications import is_push_endpoint
    assert is_push_endpoint(url) is allowed


def test_push_test_reports_the_service_error(tmp_path):
    class Rejected(Exception):
        class response:
            status_code = 403

    def sender(device, payload, private):
        raise Rejected()

    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc, CONFIG,
                              state=MemoryState(), push_sender=sender))
    AUTH.update(bearer(c, ADMIN_PWD))
    c.post("/api/push/subscribe", headers=partner(c), json=DEVICE)
    report = c.post("/api/push/test", headers=AUTH).json()
    assert report == {"sent": 0, "results": [{"service": "Google", "ok": False, "detail": "error 403"}]}
    assert c.post("/api/notes", headers=AUTH,
                  json={"kind": "moment", "title": "x"}).status_code == 201


def test_keepalive_touches_storage_without_exposing_anything(tmp_path):
    class Counting(MemoryState):
        reads = 0

        def get(self, key):
            Counting.reads += 1
            return super().get(key)

    uc = ManageNotesUseCase(SqliteNoteRepository(tmp_path / "t.db"),
                            LocalMediaStorage(tmp_path / "up"))
    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc, CONFIG, state=Counting()))
    r = c.get("/api/keepalive")
    assert r.status_code == 200 and r.json() == {"ok": True}
    assert Counting.reads == 1

    class Broken(MemoryState):
        def get(self, key):
            raise RuntimeError("secreto interno")

    c = TestClient(create_app(FakeSongs(), FakeLyrics(), uc, CONFIG, state=Broken()))
    r = c.get("/api/keepalive")
    assert r.status_code == 503 and "secreto" not in r.text
