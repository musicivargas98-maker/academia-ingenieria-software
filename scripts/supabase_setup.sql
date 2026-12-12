-- =====================================================================
-- Academia de Ingeniería de Software · sincronización entre dispositivos
-- Ejecuta este script UNA vez en Supabase: SQL Editor → New query → Run.
-- Crea la tabla donde se guarda tu progreso y la protege para que cada
-- usuario solo pueda leer y modificar su propia fila (Row Level Security).
-- Se puede volver a ejecutar sin problema.
-- =====================================================================

create table if not exists public.progreso (
  user_id    uuid primary key default auth.uid() references auth.users (id) on delete cascade,
  data       jsonb       not null,
  rev        bigint      not null default 1,
  updated_at timestamptz not null default now(),
  constraint progreso_tamano check (pg_column_size(data) < 2000000)
);

alter table public.progreso enable row level security;

drop policy if exists "leer mi progreso" on public.progreso;
drop policy if exists "crear mi progreso" on public.progreso;
drop policy if exists "actualizar mi progreso" on public.progreso;

create policy "leer mi progreso" on public.progreso
  for select to authenticated using ((select auth.uid()) = user_id);

create policy "crear mi progreso" on public.progreso
  for insert to authenticated with check ((select auth.uid()) = user_id);

create policy "actualizar mi progreso" on public.progreso
  for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);

-- Solo los usuarios que iniciaron sesión pueden tocar la tabla (sin borrar filas desde la app).
revoke all on public.progreso from anon;
grant select, insert, update on public.progreso to authenticated;
