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
| `MACAMI_ADMIN_PASSWORD` | tu contraseña (usa una frase larga). Tu usuario es `admin` |
| `SUPABASE_URL` | la URL del paso 1 |
| `SUPABASE_SERVICE_KEY` | la secret key del paso 1 |

4. Pulsa **Apply** y espera. Tu dirección será parecida a `https://macami-xxxx.onrender.com`.

Cada cambio que subas a `main` se publica solo.

## Buscar canciones completas (opcional, gratis)

1. Entra a [Google Cloud Console](https://console.cloud.google.com) y crea un proyecto.
2. En **APIs y servicios → Biblioteca**, busca **YouTube Data API v3** y pulsa **Habilitar**.
3. En **APIs y servicios → Credenciales**, **Crear credenciales → Clave de API**.
4. Restringe la clave a **YouTube Data API v3**.
5. En Render, **Environment**, agrega `MACAMI_YOUTUBE_API_KEY` y vuelve a desplegar.

La cuota gratuita ronda las 100 búsquedas al día. No necesita tarjeta.

La app usa el reproductor oficial de YouTube, sujeto a las
[Condiciones de YouTube](https://www.youtube.com/t/terms) y a la
[Política de privacidad de Google](https://policies.google.com/privacy).

## 3. En el celular

1. Entra tú con el usuario `admin`.
2. En tu cuenta pulsa **Invitar a mi pareja** y envíale el enlace.
3. Tu pareja se registra con su nombre, fechas y contraseña, e instala la app:

- **Android (Chrome):** botón **Instalar** en Inicio, o menú → "Instalar app".
- **iPhone (Safari):** **Compartir** → "Agregar a pantalla de inicio".

> **Si ya la tenías publicada:** vuelve a ejecutar `supabase/schema.sql` para crear la
> tabla de cuentas. Es seguro repetirlo.

## Avisos al celular

No hay que configurar nada: las claves se generan solas la primera vez.

1. Tu pareja instala la app y, en Inicio, toca **Activar avisos**.
2. En tu cuenta verás cuántos dispositivos reciben y puedes **Enviar aviso de prueba**.

En iPhone requiere iOS 16.4 o superior y la app agregada a la pantalla de inicio.
Los avisos no muestran el contenido de las cartas.

## Mantenerla despierta (opcional, gratis)

1. Crea una cuenta en [cron-job.org](https://cron-job.org).
2. **Create cronjob** con la dirección `https://TU-APP.onrender.com/api/keepalive`.
3. Ejecútalo **cada 10 minutos**.

Así Render no apaga la app (tras 15 minutos sin visitas) y Supabase no se pausa por
falta de actividad. Un servicio gratuito de Render usa unas 744 de sus 750 horas
mensuales si está encendido todo el mes.

## Límites del plan gratuito (revísalos, pueden cambiar)

- Render apaga el servicio tras 15 minutos sin visitas. La primera apertura tarda cerca de un minuto.
- Supabase pausa el proyecto tras 7 días con poca actividad. Se reactiva desde su panel.
- Supabase Free incluye 0,5 GB de base de datos y 1 GB de archivos, **sin copias de seguridad**.
