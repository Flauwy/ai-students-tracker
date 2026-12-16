import { useState } from "react";
import { api } from "../api/client";

const inp = {
  padding: "7px 10px",
  border: "1px solid #cbd5e1",
  borderRadius: 6,
  fontSize: 14,
  width: "100%",
};

export function SlotForm({ labs, onCreated }) {
  const [form, setForm] = useState({
    lab_id: labs[0]?.id || "",
    date: "",
    time_start: "",
    time_end: "",
    capacity: 1,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  function set(field) {
    return (e) => setForm((f) => ({ ...f, [field]: e.target.value }));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await api.post("/slots", {
        ...form,
        lab_id: Number(form.lab_id),
        capacity: Number(form.capacity),
      });
      onCreated?.();
      setForm((f) => ({ ...f, date: "", time_start: "", time_end: "", capacity: 1 }));
    } catch (e) {
      setError(e.response?.data?.detail || "Ошибка создания слота");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} style={{ display: "grid", gap: 10, maxWidth: 400 }}>
      <label style={{ fontSize: 13, fontWeight: 600 }}>
        Лаборатория
        <select value={form.lab_id} onChange={set("lab_id")} style={{ ...inp, marginTop: 4 }}>
          {labs.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
        </select>
      </label>
      <label style={{ fontSize: 13, fontWeight: 600 }}>
        Дата
        <input type="date" value={form.date} onChange={set("date")} required style={{ ...inp, marginTop: 4 }} />
      </label>
      <label style={{ fontSize: 13, fontWeight: 600 }}>
        Начало
        <input type="time" value={form.time_start} onChange={set("time_start")} required style={{ ...inp, marginTop: 4 }} />
      </label>
      <label style={{ fontSize: 13, fontWeight: 600 }}>
        Конец
        <input type="time" value={form.time_end} onChange={set("time_end")} required style={{ ...inp, marginTop: 4 }} />
      </label>
      <label style={{ fontSize: 13, fontWeight: 600 }}>
        Мест
        <input type="number" min={1} value={form.capacity} onChange={set("capacity")} required style={{ ...inp, marginTop: 4 }} />
      </label>
      {error && <p style={{ color: "red", fontSize: 13 }}>{error}</p>}
      <button
        type="submit"
        disabled={loading}
        style={{
          padding: "8px 20px",
          background: "#4f46e5",
          color: "#fff",
          border: "none",
          borderRadius: 6,
          fontWeight: 600,
          cursor: "pointer",
        }}
      >
        {loading ? "Создаю..." : "Создать слот"}
      </button>
    </form>
  );
}
