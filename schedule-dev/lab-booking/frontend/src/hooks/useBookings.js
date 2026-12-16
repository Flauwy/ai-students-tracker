import { useState, useEffect, useCallback } from "react";
import { api } from "../api/client";

export function useMyBookings() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetch = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const { data } = await api.get("/bookings/my");
      setBookings(data);
    } catch (e) {
      setError(e.response?.data?.detail || "Ошибка загрузки броней");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetch(); }, [fetch]);

  return { bookings, loading, error, refresh: fetch };
}

export async function bookSlot(slotId) {
  const { data } = await api.post("/bookings", { slot_id: slotId });
  return data;
}

export async function cancelBooking(bookingId) {
  await api.delete(`/bookings/${bookingId}`);
}
