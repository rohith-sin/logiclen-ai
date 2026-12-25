-- Usage counters for LogicLens AI. Run this once in the Supabase SQL editor.
-- It is safe to run again: existing counts are kept.
--
-- The table is in a schema that the Data API does not expose. The only way in is the two
-- functions below, and only the server's secret key may call them.

create schema if not exists private;

create table if not exists private.usage (
  period     text        not null,  -- a day in India, or a minute
  name       text        not null,  -- what is counted; visitors appear only as a keyed hash
  used       bigint      not null default 0,
  created_at timestamptz not null default now(),
  primary key (period, name)
);
alter table private.usage enable row level security;
revoke all on schema private from public, anon, authenticated;
revoke all on private.usage from public, anon, authenticated;

-- Takes every claim, or none of them. Returns the name of the first limit that is reached,
-- or null when everything was taken. A claim is {period, name, amount, cap}.
create or replace function public.take_usage(claims jsonb)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  refused text;
begin
  insert into private.usage (period, name)
    select c.period, c.name
    from jsonb_to_recordset(claims) as c(period text, name text)
    order by c.period, c.name
  on conflict do nothing;

  -- Hold the counters until this transaction ends, always in the same order, so two
  -- requests can neither pass the same limit together nor wait for each other forever.
  perform 1
    from private.usage u
    where (u.period, u.name) in (
      select c.period, c.name from jsonb_to_recordset(claims) as c(period text, name text)
    )
    order by u.period, u.name
    for update;

  select c.value ->> 'name' into refused
    from jsonb_array_elements(claims) with ordinality as c(value, place)
    join private.usage u
      on u.period = c.value ->> 'period' and u.name = c.value ->> 'name'
    where u.used + (c.value ->> 'amount')::bigint > (c.value ->> 'cap')::bigint
    order by c.place
    limit 1;
  if refused is not null then
    return refused;
  end if;

  update private.usage u
    set used = u.used + c.amount
    from jsonb_to_recordset(claims) as c(period text, name text, amount bigint)
    where u.period = c.period and u.name = c.name;
  return null;
end;
$$;

-- Deletes counters that are over three days old. The daily check calls this.
create or replace function public.tidy_usage()
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
  removed integer;
begin
  delete from private.usage where created_at < now() - interval '3 days';
  get diagnostics removed = row_count;
  return removed;
end;
$$;

revoke all on function public.take_usage(jsonb) from public, anon, authenticated;
revoke all on function public.tidy_usage() from public, anon, authenticated;
grant execute on function public.take_usage(jsonb) to service_role;
grant execute on function public.tidy_usage() to service_role;
