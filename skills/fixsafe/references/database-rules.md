# Database rules

If a browser or phone talks directly to the database, its rules are the only lock.

## For every table, collection, function, view and bucket

Write who can read, create, update and delete, and quote the rule. Flag:

- No rule at all, or row security switched off
- Rules that always allow, such as `USING (true)` or `if true`
- Rules that check only "logged in" and not ownership
- Update rules that do not stop the owner field from being changed
- Rules that let users edit their own role, plan or balance

## Supabase and PostgreSQL

- Turn on row security for every table in an exposed schema. Tables made by SQL or an AI tool may start with it off.
- Use both `USING` (which rows) and `WITH CHECK` (what may be written).
- Keep the secret or `service_role` key on the server. It bypasses row security.
- Do not base permission on `user_metadata`, because users can edit it.
- Views can bypass row security. On PostgreSQL 15+, use `security_invoker = true`.
- Review `SECURITY DEFINER` functions: check the caller inside, set `search_path`, limit who can execute.
- Storage buckets need their own policies.
- Remove wide grants, such as `grant all ... to anon`. Row security limits rows, and grants limit actions.
- Add indexes used by policies and a statement time limit.

Example for a private table:

```sql
alter table public.orders enable row level security;

create policy "read own orders" on public.orders
  for select to authenticated
  using ((select auth.uid()) = user_id);

create policy "create own orders" on public.orders
  for insert to authenticated
  with check ((select auth.uid()) = user_id);
```

Do not add update or delete policies until a feature needs them. If prices or status live in the table, create rows through the server instead.

## Firebase

- Start from deny. Add narrow rules for each path. Check Firestore, Realtime Database and Storage separately.
- Validate field names, types and sizes, and compare owner fields with `request.auth.uid`.
- Store roles in custom claims set by the server.
- Use App Check as an extra signal, not as permission.

## Other databases

- Do not allow connections from every address. Use a private network or a short allow-list, and TLS.
- MongoDB: never pass a request body as a filter. Check each value's type first, and avoid `$where`.
- Never keep the default password of a database, cache or admin tool.

## Prove it

Write rule tests with user A, user B and no login, for each action. Run them on a local or test project, never on production data. Before changing live rules, show the exact change and a way to undo it.
