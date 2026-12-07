-- Esquema para el driver `supabase`. Ejecútalo en el SQL Editor de TU proyecto.
-- RLS activado SIN políticas: la tabla solo es accesible con la clave
-- service_role, que usa únicamente tu backend (nunca el navegador).

create table if not exists public.notes (
  id                  text primary key,
  kind                text not null check (kind in ('dedication','open_when','moment')),
  title               text not null,
  body                text not null default '',
  author              text not null default '',
  song_id             text,
  song_start_seconds  integer check (song_start_seconds is null or song_start_seconds >= 0),
  highlighted_line    text,
  unlock_at           timestamptz,
  attachment_ids      text[] not null default '{}',
  created_at          timestamptz not null default now(),
  event_date          date
);

alter table public.notes enable row level security;

-- Bucket PRIVADO para imágenes (sin acceso público; solo URLs firmadas).
insert into storage.buckets (id, name, public)
values ('macami-media', 'macami-media', false)
on conflict (id) do nothing;

-- Desde 2026 los proyectos nuevos requieren permisos explícitos para la API de datos.
-- Solo se conceden al rol del backend; anon y authenticated no tienen acceso.
grant usage on schema public to service_role;
grant select, insert, update, delete on public.notes to service_role;

-- Cuenta de la pareja e invitaciones. La contraseña solo se guarda como hash.
create table if not exists public.app_state (
  key    text primary key,
  value  jsonb not null
);
alter table public.app_state enable row level security;
grant select, insert, update, delete on public.app_state to service_role;

-- Duración del fragmento de canción (15, 20 o 30 segundos).
alter table public.notes add column if not exists clip_seconds integer;

-- Canciones completas desde YouTube.
alter table public.notes add column if not exists youtube_id text;
