import { useState, useEffect, useCallback } from "react";
import { api } from "../api/client";

export function useSlots(filters = {}) {
  const [slots, setSlots] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const fetch = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = {};
      if (filters.lab_id) params.lab_id = filters.lab_id;
      if (filters.date_from) params.date_from = filters.date_from;
      if (filters.date_to) params.date_to = filters.date_to;
      const { data } = await api.get("/slots", { params });
      setSlots(data);
    } catch (e) {
      setError(e.response?.data?.detail || "Ошибка загрузки слотов");
    } finally {
      setLoading(false);
    }
  }, [filters.lab_id, filters.date_from, filters.date_to]);

  useEffect(() => { fetch(); }, [fetch]);

  return { slots, loading, error, refresh: fetch };
}
