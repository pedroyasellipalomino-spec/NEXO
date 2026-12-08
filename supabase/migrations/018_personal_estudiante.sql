-- Personal que también estudia (08/12/2026): el dueño y la administración indican si son estudiantes.
-- Con carnet usan el estado de cuenta y el estacionamiento sin perder su rol; sin carnet vuelven a ser solo cuenta del equipo.
-- protect_profile no deja cambiar el carnet directo: esta función lo hace por la propia cuenta, solo para dueño y administración.
create or replace function public.set_my_student(p_carnet text) returns void
language plpgsql security definer set search_path = public as $$
declare c text := nullif(regexp_replace(coalesce(p_carnet, ''), '\D', '', 'g'), '');
begin
  if coalesce(public.my_role(), '') not in ('owner', 'admin') then
    raise exception 'Solo el dueño y la administración pueden marcarse como estudiantes';
  end if;
  if c is not null and (length(c) < 5 or length(c) > 11) then
    raise exception 'El carnet debe tener entre 5 y 11 dígitos';
  end if;
  if c is not null and exists (select 1 from public.profiles where carnet = c and id <> auth.uid()) then
    raise exception 'Ese carnet ya está registrado en otra cuenta';
  end if;
  perform set_config('nexo.role_change', 'on', true);
  update public.profiles set carnet = c where id = auth.uid();
end $$;
revoke all on function public.set_my_student(text) from public, anon;
grant execute on function public.set_my_student(text) to authenticated;
