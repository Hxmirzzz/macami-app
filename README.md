# Macami App

Reproductor de letras sincronizadas con dedicatorias privadas para parejas.
Un mismo núcleo (arquitectura hexagonal) sirve a **dos interfaces**: la consola (CLI) y una
**API HTTP** que alimenta una web interactiva en 3D (React + Vite).

> 🔒 **Este repositorio no contiene datos personales.** Cada pareja usa su propia instancia:
> las notas e imágenes viven en *tu* almacenamiento (SQLite local o *tu* Supabase), nunca en
> el código. Ver [SECURITY.md](SECURITY.md).

## Estructura

```
backend/            Python: dominio, casos de uso, adaptadores, CLI y API
  src/domain/         entidades, puertos y servicios (sin dependencias externas)
  src/application/    casos de uso
  src/infrastructure/ Deezer, LRCLIB, lyrics.ovh, pygame, SQLite, Supabase
  src/interface_adapters/
    cli/              consola (como siempre)
    http/             API FastAPI
docs/               esquema de Supabase y alineación con ISO 27001
web/                React + Vite + TypeScript + 3D (three.js) + Motion
```

## Probar la web completa

Necesitas Python 3.12 o 3.13 y Node 20 o superior. En Windows usa una carpeta de ruta corta.

**1. API** (primera terminal):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # en Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env             # y escribe tu MACAMI_ADMIN_PASSWORD
python -m src.tools.seed_demo    # opcional: datos de ejemplo ficticios
uvicorn src.interface_adapters.http.server:app --port 8000
```

**2. Web** (segunda terminal):

```bash
cd web
npm install
npm run dev
```

Abre `http://localhost:5173` y entra con el usuario `admin` y tu contraseña.

| Rol | Cómo accede | Puede |
|---|---|---|
| Admin (tú) | `MACAMI_ADMIN_PASSWORD` | ver, crear, editar, borrar e invitar |
| Espectador (tu pareja) | se registra con tu enlace de invitación | solo ver; las cartas con fecha siguen bloqueadas |

| Sección | Qué probar |
|---|---|
| Música | buscar, reproducir, arrastrar el vinilo, ajustar la letra |
| Dedicatorias | crear con canción, línea y foto; abrir el sobre; responder; copiar enlace |
| Historia | agregar momentos con fecha y recorrerlos |
| Abrir cuando | carta libre y carta con fecha (cuenta regresiva) |
| Juegos | quiz de 5 segundos, canción del día y estadísticas |

## Publicarla en internet

Guía paso a paso para Supabase y Render (plan gratuito): [docs/DEPLOY.md](docs/DEPLOY.md).

## Consola (igual que antes)

```bash
cd backend
pip install -r requirements.txt
python -m src.main
```

## API HTTP

```bash
cd backend
cp .env.example .env        # y edita tus valores (el archivo .env nunca se sube)
uvicorn src.interface_adapters.http.server:app --reload
```

Documentación interactiva en `http://localhost:8000/docs`.

| Endpoint | Acceso |
|---|---|
| `GET /api/songs/search?q=`, `/api/songs/chart`, `/api/songs/{id}`, `/api/songs/{id}/lyrics`, `/api/songs/{id}/audio` | público |
| `POST /api/auth/login`, `/api/invites/check`, `/api/register` | público (con límite de intentos) |
| `POST /api/invites`, `DELETE /api/partner` | solo admin |
| `GET /api/notes`, `GET /api/media` | sesión de cualquiera de los dos |
| `POST/PUT/DELETE /api/notes`, `POST /api/media` | solo admin |

## Dónde guardar tus notas e imágenes

Elige con `MACAMI_STORAGE_DRIVER` en tu `.env`:

| Driver | Costo | Cuándo usarlo |
|---|---|---|
| `sqlite` (por defecto) | gratis, sin cuenta | corre en tu equipo; los datos no salen de ahí |
| `supabase` | plan gratuito | para publicar la web; ejecuta [docs/supabase/schema.sql](docs/supabase/schema.sql) en tu proyecto |

Para añadir otro backend (R2, PocketBase…) implementa los puertos `NoteRepository` y
`MediaStorage` y regístralo en `infrastructure/storage/factory.py`.

## Tests

```bash
cd backend
pytest
```

## Nota sobre las letras

Las letras pertenecen a sus titulares de derechos. La app las consulta (LRCLIB, lyrics.ovh)
y las muestra, pero no las almacena.

## Licencia

MIT
