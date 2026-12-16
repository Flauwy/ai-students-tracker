import { useState, useEffect, useCallback } from "react";
import { HeatCalendar } from "../components/HeatCalendar";
import { api } from "../api/client";

const PAIR_TIMES = {
  1: "08:30–10:00",
  2: "10:15–11:45",
  3: "12:00–13:30",
  4: "14:15–15:45",
  5: "16:00–17:30",
};

const TRACK_LABELS = {
  robotics: "Робототехника",
  neural: "Локальные нейронные сети",
};

export function StudentView({ user }) {
  // discipline_id из JWT означает, что дисциплина предзадана через LTI-параметры
  const ltiDiscId = user.discipline_id || null;

  const [disciplines, setDisciplines] = useState([]);
  const [discId, setDiscId] = useState(() => {
    if (ltiDiscId) return ltiDiscId;
    const saved = localStorage.getItem("selected_discipline_id");
    return saved ? Number(saved) : null;
  });
  const [slots, setSlots] = useState([]);
  const [myBookings, setMyBookings] = useState([]);
  const [progress, setProgress] = useState(null);
  const [tab, setTab] = useState("calendar");
  const [cancelErr, setCancelErr] = useState(null);
  const [enrolled, setEnrolled] = useState(!!(ltiDiscId || localStorage.getItem("selected_discipline_id")));

  useEffect(() => {
    api.get("/disciplines").then(({ data }) => {
      setDisciplines(data);
    });
  }, []);

  const selectedDisc = disciplines.find((d) => d.id === discId);

  const loadSlots = useCallback(async () => {
    if (!discId) return;
    const { data } = await api.get(`/slots?discipline_id=${discId}`);
    setSlots(data);
  }, [discId]);

  const loadBookings = useCallback(async () => {
    const { data } = await api.get("/bookings/my");
    setMyBookings(data);
  }, []);

  const loadProgress = useCallback(async () => {
    if (!discId) return;
    const { data } = await api.get(`/bookings/my/progress?discipline_id=${discId}`);
    setProgress(data);
  }, [discId]);

  useEffect(() => {
    if (discId) {
      loadSlots();
      loadProgress();
    }
  }, [discId]);

  useEffect(() => {
    loadBookings();
  }, []);

  function onBooked() {
    loadSlots();
    loadBookings();
    loadProgress();
  }

  function selectDiscipline(id) {
    setDiscId(id);
    localStorage.setItem("selected_discipline_id", String(id));
    setEnrolled(true);
  }

  async function handleCancel(bookingId) {
    setCancelErr(null);
    try {
      await api.delete(`/bookings/${bookingId}`);
      onBooked();
    } catch (e) {
      setCancelErr(e.response?.data?.detail || "Ошибка отмены");
    }
  }

  const myBookingSlotIds = new Set(myBookings.map((b) => b.slot_id));

  const tabStyle = (t) => ({
    padding: "8px 20px", border: "none",
    borderBottom: tab === t ? "2px solid #4f46e5" : "2px solid transparent",
    background: "none", cursor: "pointer",
    fontWeight: tab === t ? 700 : 400,
    color: tab === t ? "#4f46e5" : "#64748b",
    fontSize: 14,
  });

  // ── Выбор дисциплины (если ещё не выбрана) ───────────────────────────────
  if (!enrolled || !discId) {
    const robotics = disciplines.filter((d) => d.track === "robotics");
    const neural = disciplines.filter((d) => d.track === "neural");

    return (
      <div style={{ maxWidth: 600, margin: "40px auto", padding: "0 16px" }}>
        <h1 style={{ fontSize: 20, marginBottom: 4 }}>Запись в лабораторию</h1>
        <p style={{ color: "#64748b", marginBottom: 24, fontSize: 14 }}>
          Привет, {user.name}! Выберите вашу дисциплину на этот семестр.
        </p>

        {[
          { label: "Робототехника", items: robotics },
          { label: "Локальные нейронные сети", items: neural },
        ].map(({ label, items }) => items.length > 0 && (
          <div key={label} style={{ marginBottom: 24 }}>
            <div style={{ fontSize: 13, fontWeight: 600, color: "#64748b", marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.05em" }}>
              {label}
            </div>
            {items.map((d) => (
              <button
                key={d.id}
                onClick={() => selectDiscipline(d.id)}
                style={{
                  display: "block", width: "100%", textAlign: "left",
                  padding: "14px 16px", marginBottom: 8,
                  border: "1px solid #e2e8f0", borderRadius: 10,
                  background: "#fff", cursor: "pointer",
                  transition: "border-color 0.15s, box-shadow 0.15s",
                }}
                onMouseEnter={(e) => { e.currentTarget.style.borderColor = "#4f46e5"; e.currentTarget.style.boxShadow = "0 0 0 3px #eef2ff"; }}
                onMouseLeave={(e) => { e.currentTarget.style.borderColor = "#e2e8f0"; e.currentTarget.style.boxShadow = "none"; }}
              >
                <div style={{ fontWeight: 600, fontSize: 15 }}>{d.name}</div>
                <div style={{ fontSize: 12, color: "#94a3b8", marginTop: 2 }}>
                  {d.date_from} — {d.date_to} · {d.required_visits} посещений
                </div>
              </button>
            ))}
          </div>
        ))}

        {disciplines.length === 0 && (
          <p style={{ color: "#94a3b8" }}>Дисциплины пока не добавлены. Обратитесь к преподавателю.</p>
        )}
      </div>
    );
  }

  // ── Основной интерфейс ────────────────────────────────────────────────────
  return (
    <div style={{ maxWidth: 860, margin: "0 auto", padding: "24px 16px" }}>
      <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", marginBottom: 16, flexWrap: "wrap", gap: 8 }}>
        <div>
          <h1 style={{ fontSize: 20, marginBottom: 2 }}>Запись в лабораторию</h1>
          <p style={{ color: "#64748b", fontSize: 14 }}>{user.name}</p>
        </div>
        <div style={{ textAlign: "right" }}>
          <div style={{ fontWeight: 600, fontSize: 15 }}>{selectedDisc?.name}</div>
          {!ltiDiscId && (
            <button
              onClick={() => setEnrolled(false)}
              style={{ fontSize: 12, color: "#94a3b8", background: "none", border: "none", cursor: "pointer", padding: 0, marginTop: 2 }}
            >
              Сменить дисциплину
            </button>
          )}
        </div>
      </div>

      {/* Прогресс */}
      {progress && (
        <div style={{
          background: "#f8fafc", border: "1px solid #e2e8f0", borderRadius: 10,
          padding: "12px 16px", marginBottom: 20, display: "flex", gap: 24, flexWrap: "wrap", alignItems: "center",
        }}>
          <div>
            <div style={{ fontSize: 12, color: "#64748b" }}>Требуется</div>
            <div style={{ fontSize: 22, fontWeight: 700 }}>{progress.required}</div>
          </div>
          <div>
            <div style={{ fontSize: 12, color: "#64748b" }}>Записано</div>
            <div style={{ fontSize: 22, fontWeight: 700, color: "#16a34a" }}>{progress.booked}</div>
          </div>
          <div>
            <div style={{ fontSize: 12, color: "#64748b" }}>Осталось</div>
            <div style={{ fontSize: 22, fontWeight: 700, color: progress.remaining > 0 ? "#dc2626" : "#16a34a" }}>
              {progress.remaining}
            </div>
          </div>
          <div style={{ flex: 1, minWidth: 120 }}>
            <div style={{ width: "100%", height: 10, background: "#e2e8f0", borderRadius: 5, overflow: "hidden" }}>
              <div style={{
                height: "100%",
                width: `${Math.min(100, Math.round(progress.booked / progress.required * 100))}%`,
                background: "#4f46e5", borderRadius: 5, transition: "width 0.3s",
              }} />
            </div>
          </div>
        </div>
      )}

      <div style={{ borderBottom: "1px solid #e2e8f0", marginBottom: 20 }}>
        <button style={tabStyle("calendar")} onClick={() => setTab("calendar")}>Календарь слотов</button>
        <button style={tabStyle("my")} onClick={() => setTab("my")}>
          Мои записи {myBookings.length > 0 && `(${myBookings.length})`}
        </button>
      </div>

      {tab === "calendar" && (
        <HeatCalendar
          slots={slots}
          myBookingSlotIds={myBookingSlotIds}
          onBooked={onBooked}
          disciplineId={discId}
        />
      )}

      {tab === "my" && (
        <div>
          {cancelErr && <p style={{ color: "#ef4444", fontSize: 13, marginBottom: 8 }}>{cancelErr}</p>}
          {myBookings.length === 0 && <p style={{ color: "#64748b" }}>Нет активных записей</p>}
          {myBookings.map((b) => (
            <div key={b.id} style={{
              border: "1px solid #e2e8f0", borderRadius: 8, padding: "12px 16px",
              background: "#fff", marginBottom: 8, display: "flex", alignItems: "center", gap: 12,
            }}>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 600, fontSize: 14 }}>{b.discipline_name || "—"}</div>
                <div style={{ fontSize: 13, color: "#64748b" }}>
                  {b.slot_date} · {b.pair_number} пара · {PAIR_TIMES[b.pair_number]}
                  {b.room_name && <span style={{ marginLeft: 6, color: "#94a3b8" }}>· {b.room_name}</span>}
                </div>
              </div>
              {b.attended === true && (
                <span style={{
                  fontSize: 12, fontWeight: 600, color: "#16a34a",
                  background: "#f0fdf4", border: "1px solid #bbf7d0",
                  borderRadius: 6, padding: "4px 10px", whiteSpace: "nowrap",
                }}>✓ Посетил</span>
              )}
              {b.attended === false && (
                <span style={{
                  fontSize: 12, fontWeight: 600, color: "#dc2626",
                  background: "#fef2f2", border: "1px solid #fecaca",
                  borderRadius: 6, padding: "4px 10px", whiteSpace: "nowrap",
                }}>✗ Не пришёл</span>
              )}
              <button
                onClick={() => handleCancel(b.id)}
                style={{
                  padding: "6px 14px", border: "1px solid #ef4444", borderRadius: 6,
                  color: "#ef4444", background: "#fff", cursor: "pointer", fontSize: 12,
                }}
              >
                Отменить
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
