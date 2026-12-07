# Publicar tu propia Macami (gratis)

Necesitas una cuenta de [Supabase](https://supabase.com) (guarda cartas y fotos) y una de
[Render](https://render.com) (publica la app). Tarda unos 20 minutos.

## 1. Supabase: dónde viven tus recuerdos

1. Crea un proyecto nuevo (plan Free).
2. Abre **SQL Editor**, pega todo [supabase/schema.sql](supabase/schema.sql) y pulsa **Run**.
3. Anota dos datos (**Project Settings**):
   - la **URL del proyecto** (`https://xxxx.supabase.co`),
   - la **secret key** (o `service_role`). Es secreta: no la compartas ni la subas al repo.

## 2. Render: publicar la app

1. Entra con tu cuenta de GitHub.
2. **New → Blueprint** y elige tu repositorio. Render lee `render.yaml`.
3. Completa lo que pide:

| Variable | Qué poner |
|---|---|
| `MACAMI_ADMIN_PASSWORD` | tu clave (usa una frase larga) |
| `MACAMI_VIEWER_PASSWORD` | la clave de tu pareja (distinta) |
| `SUPABASE_URL` | la URL del paso 1 |
| `SUPABASE_SERVICE_KEY` | la secret key del paso 1 |

4. Pulsa **Apply** y espera. Tu dirección será parecida a `https://macami-xxxx.onrender.com`.

Cada cambio que subas a `main` se publica solo.

## 3. En el celular

Abre la dirección, entra con su clave e instálala:

- **Android (Chrome):** botón **Instalar** en Inicio, o menú → "Instalar app".
- **iPhone (Safari):** **Compartir** → "Agregar a pantalla de inicio".

## Límites del plan gratuito (revísalos, pueden cambiar)

- Render apaga el servicio tras 15 minutos sin visitas. La primera apertura tarda cerca de un minuto.
- Supabase pausa el proyecto tras 7 días con poca actividad. Se reactiva desde su panel.
- Supabase Free incluye 0,5 GB de base de datos y 1 GB de archivos, **sin copias de seguridad**.
