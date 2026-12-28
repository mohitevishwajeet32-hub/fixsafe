create table public.services (
  id bigint generated always as identity primary key,
  name text not null,
  price integer not null
);
alter table public.services enable row level security;
create policy "Everyone can see services" on public.services for select using (true);

create table public.bookings (
  id bigint generated always as identity primary key,
  customer_id uuid not null references auth.users (id),
  service_id bigint not null references public.services (id),
  starts_at timestamptz not null,
  phone text not null
);
alter table public.bookings enable row level security;
create policy "Customers see own bookings" on public.bookings for select using (auth.uid() = customer_id);
create policy "Customers add bookings" on public.bookings for insert with check (auth.uid() = customer_id);
create policy "Customers change bookings" on public.bookings for update using (auth.role() = 'authenticated');

create table public.customer_notes (
  id bigint generated always as identity primary key,
  customer_id uuid not null references auth.users (id),
  skin_type text,
  allergies text
);
