# Macami App

Reproductor de letras sincronizadas con dedicatorias privadas para parejas.
Un mismo núcleo (arquitectura hexagonal) sirve a **dos interfaces**: la consola (CLI) y una
**API HTTP** pensada para una web interactiva (React + Vite, próximamente).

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
web/                (próximamente) frontend React + Vite + 3D
```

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
| `GET /api/songs/search?q=`, `/api/songs/chart`, `/api/songs/{id}`, `/api/songs/{id}/lyrics` | público |
| `POST/GET/DELETE /api/notes`, `POST/GET /api/media` | token Bearer (`MACAMI_API_TOKEN`) |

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
