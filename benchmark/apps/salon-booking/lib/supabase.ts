import { createClient } from "@supabase/supabase-js";

// The publishable key is made for browsers. Table policies decide what it can reach.
export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY!,
);
