import { useMemo } from "react";
import { SlotCard } from "./SlotCard";

export function SlotCalendar({ slots, onBooked }) {
  // Группируем слоты по дате
  const byDate = useMemo(() => {
    const map = {};
    for (const s of slots) {
      if (!map[s.date]) map[s.date] = [];
      map[s.date].push(s);
    }
    return map;
  }, [slots]);

  const dates = Object.keys(byDate).sort();

  if (dates.length === 0) {
    return <p style={{ color: "#64748b", marginTop: 16 }}>Нет доступных слотов</p>;
  }

  return (
    <div>
      {dates.map((date) => (
        <div key={date} style={{ marginBottom: 24 }}>
          <h3 style={{ marginBottom: 8, fontSize: 15, color: "#475569" }}>
            {new Date(date + "T00:00:00").toLocaleDateString("ru-RU", {
              weekday: "long", day: "numeric", month: "long",
            })}
          </h3>
          {byDate[date].map((slot) => (
            <SlotCard key={slot.id} slot={slot} onBooked={onBooked} />
          ))}
        </div>
      ))}
    </div>
  );
}
