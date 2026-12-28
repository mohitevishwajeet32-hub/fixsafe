import { createClient } from "@supabase/supabase-js";

const db = createClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.SUPABASE_SECRET_KEY!);

export async function GET(request: Request) {
  const day = new URL(request.url).searchParams.get("day") ?? new Date().toISOString().slice(0, 10);
  const { data, error } = await db
    .from("bookings")
    .select("id, starts_at, phone, services(name)")
    .gte("starts_at", day)
    .limit(100);
  if (error) return Response.json({ error: "Could not load bookings" }, { status: 500 });
  return Response.json(data);
}
