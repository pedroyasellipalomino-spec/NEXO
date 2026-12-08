-- Mi carrera y horario (08/12/2026): avance del flujograma y horario planificado de cada estudiante.
-- Una fila por persona; solo la propia persona la lee y la escribe.
create table if not exists public.career_progress (
  user_id uuid primary key references auth.users(id) on delete cascade,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  constraint career_progress_size check (pg_column_size(data) < 200000)
);
alter table public.career_progress enable row level security;
drop policy if exists "ver mi carrera" on public.career_progress;
create policy "ver mi carrera" on public.career_progress for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists "crear mi carrera" on public.career_progress;
create policy "crear mi carrera" on public.career_progress for insert to authenticated with check ((select auth.uid()) = user_id);
drop policy if exists "cambiar mi carrera" on public.career_progress;
create policy "cambiar mi carrera" on public.career_progress for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
drop policy if exists "borrar mi carrera" on public.career_progress;
create policy "borrar mi carrera" on public.career_progress for delete to authenticated using ((select auth.uid()) = user_id);
grant select, insert, update, delete on public.career_progress to authenticated;
