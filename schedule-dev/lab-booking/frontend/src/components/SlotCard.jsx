import { useState } from "react";
import { bookSlot } from "../hooks/useBookings";

const styles = {
  card: {
    border: "1px solid #e2e8f0",
    borderRadius: 8,
    padding: "12px 16px",
    background: "#fff",
    display: "flex",
    alignItems: "center",
    gap: 16,
    marginBottom: 8,
  },
  time: { fontWeight: 600, minWidth: 100, fontSize: 15 },
  seats: { color: "#64748b", fontSize: 13, flex: 1 },
  btn: {
    padding: "6px 16px",
    borderRadius: 6,
    border: "none",
    cursor: "pointer",
    fontWeight: 600,
    fontSize: 13,
  },
};

export function SlotCard({ slot, onBooked }) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const isFull = slot.available <= 0;
  const isBlocked = slot.is_blocked;

  async function handleBook() {
    setLoading(true);
    setError(null);
    try {
      await bookSlot(slot.id);
      onBooked?.();
    } catch (e) {
      setError(e.response?.data?.detail || "Ошибка записи");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={styles.card}>
      <span style={styles.time}>
        {slot.time_start.slice(0, 5)} – {slot.time_end.slice(0, 5)}
      </span>
      <span style={styles.seats}>
        {isBlocked
          ? "🔒 Заблокирован"
          : isFull
          ? "Мест нет"
          : `Свободно: ${slot.available} / ${slot.capacity}`}
      </span>
      {!isBlocked && !isFull && (
        <button
          style={{ ...styles.btn, background: "#4f46e5", color: "#fff" }}
          onClick={handleBook}
          disabled={loading}
        >
          {loading ? "..." : "Записаться"}
        </button>
      )}
      {error && <span style={{ color: "red", fontSize: 12 }}>{error}</span>}
    </div>
  );
}
