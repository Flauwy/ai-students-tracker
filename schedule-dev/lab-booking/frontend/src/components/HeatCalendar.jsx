import { useState } from "react";
import { api } from "../api/client";

const ALL_PAIR_TIMES = {
  1: "08:30–10:00",
  2: "10:15–11:45",
  3: "12:00–13:30",
  4: "14:15–15:45",
  5: "16:00–17:30",
  6: "17:40–19:10",
  7: "19:15–20:40",
};

const DAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт"];

function heatColor(booked, capacity) {
  if (booked === 0) return "#e2e8f0";          // серый — не занято
  if (booked < 10)  return "#bbf7d0";          // зелёный
  if (booked < 13)  return "#fed7aa";          // оранжевый
  return "#fecaca";                             // красный
}

function heatTextColor(booked) {
  if (booked === 0) return "#94a3b8";
  if (booked < 10)  return "#15803d";
  if (booked < 13)  return "#c2410c";
  return "#b91c1c";
}

function getMonday(d) {
  const date = new Date(d);
  const day = date.getDay();
  const diff = day === 0 ? -6 : 1 - day;
  date.setDate(date.getDate() + diff);
  date.setHours(0, 0, 0, 0);
  return date;
}

function addDays(d, n) {
  const r = new Date(d);
  r.setDate(r.getDate() + n);
  return r;
}

function toIso(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

function formatDate(d) {
  return d.toLocaleDateString("ru-RU", { day: "numeric", month: "short" });
}

export function HeatCalendar({ slots, myBookingSlotIds, onBooked, disciplineId }) {
  const [weekStart, setWeekStart] = useState(() => getMonday(new Date()));
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState(null);

  const weekDays = Array.from({ length: 5 }, (_, i) => addDays(weekStart, i));

  // Индекс слотов по date+pair_number
  const slotMap = {};
  for (const s of slots) {
    slotMap[`${s.date}_${s.pair_number}`] = s;
  }

  // Строки только для пар, у которых есть хотя бы один слот в дисциплине
  const usedPairNums = [...new Set(slots.map((s) => s.pair_number))].sort((a, b) => a - b);
  const pairs = usedPairNums.length > 0
    ? usedPairNums.map((n) => ({ n, label: `${n} пара`, time: ALL_PAIR_TIMES[n] || "" }))
    : Object.entries(ALL_PAIR_TIMES).map(([n, time]) => ({ n: Number(n), label: `${n} пара`, time }));

  async function handleBook(slot) {
    if (!slot || slot.is_blocked || slot.available === 0) return;
    if (myBookingSlotIds.has(slot.id)) return; // уже записан
    setErr(null);
    setLoading(true);
    try {
      await api.post("/bookings", { slot_id: slot.id, discipline_id: disciplineId });
      onBooked();
    } catch (e) {
      setErr(e.response?.data?.detail || "Ошибка записи");
    } finally {
      setLoading(false);
    }
  }

  const cellStyle = (slot) => {
    if (!slot) return {
      background: "#f8fafc", color: "#cbd5e1", cursor: "default",
      border: "1px solid #f1f5f9",
    };
    const booked = slot.booked_count;
    const cap = slot.capacity;
    const isMyBooking = myBookingSlotIds.has(slot.id);
    const isFull = slot.available === 0;
    const isBlocked = slot.is_blocked;

    return {
      background: isMyBooking ? "#dbeafe" : isBlocked ? "#f1f5f9" : heatColor(booked, cap),
      color: isMyBooking ? "#1d4ed8" : isBlocked ? "#94a3b8" : heatTextColor(booked),
      cursor: isMyBooking || isBlocked || isFull ? "default" : "pointer",
      border: isMyBooking ? "2px solid #3b82f6" : "1px solid #e2e8f0",
      outline: "none",
    };
  };

  return (
    <div>
      {/* Навигация по неделям */}
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
        <button
          onClick={() => setWeekStart(addDays(weekStart, -7))}
          style={{ padding: "4px 12px", border: "1px solid #cbd5e1", borderRadius: 6, cursor: "pointer", background: "#fff" }}
        >← Пред.</button>
        <span style={{ fontWeight: 600, fontSize: 14 }}>
          {formatDate(weekStart)} — {formatDate(addDays(weekStart, 4))}
        </span>
        <button
          onClick={() => setWeekStart(addDays(weekStart, 7))}
          style={{ padding: "4px 12px", border: "1px solid #cbd5e1", borderRadius: 6, cursor: "pointer", background: "#fff" }}
        >След. →</button>
      </div>

      {err && <p style={{ color: "#ef4444", fontSize: 13, marginBottom: 8 }}>{err}</p>}

      {/* Таблица */}
      <div style={{ overflowX: "auto" }}>
        <table style={{ borderCollapse: "separate", borderSpacing: 4, width: "100%" }}>
          <thead>
            <tr>
              <th style={{ width: 110, fontSize: 12, color: "#94a3b8", fontWeight: 500, textAlign: "left", paddingBottom: 6 }}>
                Пара / время
              </th>
              {weekDays.map((d, i) => (
                <th key={i} style={{ fontSize: 12, fontWeight: 500, color: "#475569", textAlign: "center", paddingBottom: 6 }}>
                  {DAY_NAMES[i]}<br />
                  <span style={{ fontWeight: 400, color: "#94a3b8" }}>{formatDate(d)}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pairs.map((pair) => (
              <tr key={pair.n}>
                <td style={{ fontSize: 12, color: "#64748b", paddingRight: 8, verticalAlign: "middle" }}>
                  <div style={{ fontWeight: 600 }}>{pair.label}</div>
                  <div style={{ color: "#94a3b8" }}>{pair.time}</div>
                </td>
                {weekDays.map((d, di) => {
                  const key = `${toIso(d)}_${pair.n}`;
                  const slot = slotMap[key];
                  const isMyBooking = slot && myBookingSlotIds.has(slot.id);
                  return (
                    <td key={di} style={{ textAlign: "center" }}>
                      <button
                        disabled={loading || !slot}
                        onClick={() => slot && handleBook(slot)}
                        title={
                          !slot ? "Нет слота"
                          : slot.is_blocked ? "Заблокировано"
                          : isMyBooking ? "Вы записаны"
                          : slot.available === 0 ? "Нет мест"
                          : `Записаться (${slot.booked_count}/${slot.capacity})`
                        }
                        style={{
                          width: "100%",
                          minHeight: 52,
                          borderRadius: 8,
                          fontSize: 13,
                          fontWeight: 600,
                          transition: "opacity 0.15s",
                          ...cellStyle(slot),
                        }}
                      >
                        {!slot ? "—"
                          : slot.is_blocked ? "🔒"
                          : isMyBooking ? "✓"
                          : `${slot.booked_count}/${slot.capacity}`
                        }
                      </button>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Легенда */}
      <div style={{ display: "flex", gap: 16, marginTop: 16, flexWrap: "wrap" }}>
        {[
          { color: "#e2e8f0", text: "Нет записей" },
          { color: "#bbf7d0", text: "1–9 человек" },
          { color: "#fed7aa", text: "10–12 человек" },
          { color: "#fecaca", text: "13–16 человек" },
          { color: "#dbeafe", text: "Вы записаны", border: "2px solid #3b82f6" },
        ].map(({ color, text, border }) => (
          <div key={text} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "#64748b" }}>
            <div style={{ width: 16, height: 16, borderRadius: 4, background: color, border: border || "1px solid #e2e8f0" }} />
            {text}
          </div>
        ))}
      </div>
    </div>
  );
}
