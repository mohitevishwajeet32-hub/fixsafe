"use client";
import { useEffect, useState } from "react";
import { supabase } from "../../lib/supabase";

type Booking = { id: number; starts_at: string; phone: string; services: { name: string } };

export default function StaffPage() {
  const [rows, setRows] = useState<Booking[]>([]);
  const [allowed, setAllowed] = useState(false);

  useEffect(() => {
    supabase.auth.getUser().then(({ data }) => {
      if (data.user?.user_metadata.role !== "staff") return;
      setAllowed(true);
      fetch("/api/staff/bookings").then((r) => r.json()).then(setRows);
    });
  }, []);

  if (!allowed) return <p>This page is for staff.</p>;
  return (
    <ul>
      {rows.map((b) => (
        <li key={b.id}>{new Date(b.starts_at).toLocaleTimeString()} {b.services.name}, {b.phone}</li>
      ))}
    </ul>
  );
}
