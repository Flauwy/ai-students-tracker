import { useState } from "react";
import { cancelBooking } from "../hooks/useBookings";

export function BookingList({ bookings, onCancelled }) {
  const [cancelling, setCancelling] = useState(null);

  async function handleCancel(id) {
    setCancelling(id);
    try {
      await cancelBooking(id);
      onCancelled?.();
    } finally {
      setCancelling(null);
    }
  }

  if (bookings.length === 0) {
    return <p style={{ color: "#64748b" }}>У вас нет активных записей.</p>;
  }

  return (
    <div>
      {bookings.map((b) => (
        <div
          key={b.id}
          style={{
            border: "1px solid #e2e8f0",
            borderRadius: 8,
            padding: "12px 16px",
            background: "#fff",
            marginBottom: 8,
            display: "flex",
            alignItems: "center",
            gap: 16,
          }}
        >
          <div style={{ flex: 1 }}>
            <strong>{b.lab_name || "Лаборатория"}</strong>
            <div style={{ fontSize: 13, color: "#64748b" }}>
              {b.slot_date} &nbsp;
              {b.slot_time_start?.slice(0, 5)} – {b.slot_time_end?.slice(0, 5)}
            </div>
          </div>
          <button
            onClick={() => handleCancel(b.id)}
            disabled={cancelling === b.id}
            style={{
              padding: "5px 14px",
              borderRadius: 6,
              border: "1px solid #ef4444",
              background: "#fff",
              color: "#ef4444",
              cursor: "pointer",
              fontWeight: 600,
              fontSize: 13,
            }}
          >
            {cancelling === b.id ? "..." : "Отменить"}
          </button>
        </div>
      ))}
    </div>
  );
}
