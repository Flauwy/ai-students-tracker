import { useState, useEffect, useCallback } from "react";
import { api } from "../api/client";

function CopyBtn({ value, label }) {
  const [copied, setCopied] = useState(false);
  function handleCopy() {
    const el = document.createElement("textarea");
    el.value = value;
    el.style.cssText = "position:fixed;top:-9999px;left:-9999px";
    document.body.appendChild(el);
    el.select();
    document.execCommand("copy");
    document.body.removeChild(el);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }
  return (
    <button onClick={handleCopy} style={{
      padding: "2px 8px", fontSize: 11, border: "1px solid #cbd5e1",
      borderRadius: 4, background: copied ? "#f0fdf4" : "#f8fafc",
      color: copied ? "#16a34a" : "#64748b", cursor: "pointer", whiteSpace: "nowrap",
    }}>
      {copied ? "✓" : label || "Копировать"}
    </button>
  );
}

function CopyBadge({ text }) {
  const [copied, setCopied] = useState(false);
  function handleCopy() {
    const el = document.createElement("textarea");
    el.value = text;
    el.style.cssText = "position:fixed;top:-9999px;left:-9999px";
    document.body.appendChild(el);
    el.select();
    document.execCommand("copy");
    document.body.removeChild(el);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }
  return (
    <span
      onClick={handleCopy}
      title="Нажмите чтобы скопировать"
      style={{
        display: "inline-block", marginTop: 4,
        fontSize: 11, fontFamily: "monospace",
        padding: "2px 7px", borderRadius: 4, cursor: "pointer",
        background: copied ? "#f0fdf4" : "#f1f5f9",
        color: copied ? "#16a34a" : "#64748b",
        border: `1px solid ${copied ? "#bbf7d0" : "#e2e8f0"}`,
        transition: "all 0.15s",
      }}
    >
      {copied ? "✓ скопировано" : text}
    </span>
  );
}

const TRACKS = [
  { value: "robotics", label: "Робототехника" },
  { value: "neural",   label: "Локальные нейронные сети" },
];

const SEMESTERS = [
  { value: "autumn", label: "Осенний (сентябрь — январь)" },
  { value: "spring", label: "Весенний (февраль — июнь)" },
];

const PAIR_OPTIONS = [
  { n: 1, label: "1 · 08:30–10:00" },
  { n: 2, label: "2 · 10:15–11:45" },
  { n: 3, label: "3 · 12:00–13:30" },
  { n: 4, label: "4 · 14:15–15:45" },
  { n: 5, label: "5 · 16:00–17:30" },
  { n: 6, label: "6 · 17:40–19:10" },
  { n: 7, label: "7 · 19:15–20:40" },
];

const DAY_OPTIONS = [
  { n: 0, label: "Пн" },
  { n: 1, label: "Вт" },
  { n: 2, label: "Ср" },
  { n: 3, label: "Чт" },
  { n: 4, label: "Пт" },
];

const PAIR_LABELS = {
  1: "1 пара  08:30–10:00",
  2: "2 пара  10:15–11:45",
  3: "3 пара  12:00–13:30",
  4: "4 пара  14:15–15:45",
  5: "5 пара  16:00–17:30",
  6: "6 пара  17:40–19:10",
  7: "7 пара  19:15–20:40",
};

const DAY_NAMES = ["Пн", "Вт", "Ср", "Чт", "Пт"];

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

const inp = { padding: "7px 10px", border: "1px solid #cbd5e1", borderRadius: 6, fontSize: 14 };

export function InstructorView({ user }) {
  const [tab, setTab] = useState("disciplines");
  const [disciplines, setDisciplines] = useState([]);
  const [rooms, setRooms] = useState([]);
  const [slots, setSlots] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [bookingsDiscFilter, setBookingsDiscFilter] = useState("");
  const [bookingsDateFilter, setBookingsDateFilter] = useState("");
  const [bookingsNameFilter, setBookingsNameFilter] = useState("");
  const [hideCancel, setHideCancel] = useState(false);
  const [sortCol, setSortCol] = useState("slot_date");
  const [sortDir, setSortDir] = useState("desc");
  const [attBookings, setAttBookings] = useState([]);
  const [attDiscId, setAttDiscId] = useState(null);
  const [selectedDiscId, setSelectedDiscId] = useState(null);
  const [weekStart, setWeekStart] = useState(() => getMonday(new Date()));

  const [form, setForm] = useState({
    name: "", track: "robotics", semester: "autumn",
    date_from: "", date_to: "", required_visits: 24, room_id: "",
    enabled_pairs: [1, 2, 3, 4, 5],
    enabled_days: [0, 1, 2, 3, 4],
  });

  function togglePair(n) {
    setForm((f) => ({
      ...f,
      enabled_pairs: f.enabled_pairs.includes(n)
        ? f.enabled_pairs.filter((p) => p !== n)
        : [...f.enabled_pairs, n].sort((a, b) => a - b),
    }));
  }

  function toggleDay(n) {
    setForm((f) => ({
      ...f,
      enabled_days: f.enabled_days.includes(n)
        ? f.enabled_days.filter((d) => d !== n)
        : [...f.enabled_days, n].sort((a, b) => a - b),
    }));
  }
  const [formErr, setFormErr] = useState(null);
  const [formLoading, setFormLoading] = useState(false);

  const loadDisciplines = useCallback(async () => {
    const { data } = await api.get("/disciplines");
    setDisciplines(data);
    if (!selectedDiscId && data.length > 0) setSelectedDiscId(data[0].id);
  }, [selectedDiscId]);

  const loadRooms = useCallback(async () => {
    const { data } = await api.get("/rooms");
    setRooms(data);
    if (data.length > 0) {
      setSelectedRoomId(data[0].id);
      setForm((f) => ({ ...f, room_id: data[0].id }));
    }
  }, []);

  const [selectedRoomId, setSelectedRoomId] = useState(null);
  const [ltiConfig, setLtiConfig] = useState(null);
  const [expandedMoodle, setExpandedMoodle] = useState(null); // disc.id

  const loadSlots = useCallback(async () => {
    if (!selectedDiscId) return;
    const from = toIso(weekStart);
    const to = toIso(addDays(weekStart, 4));
    const { data } = await api.get(`/slots?discipline_id=${selectedDiscId}&date_from=${from}&date_to=${to}`);
    setSlots(data);
  }, [selectedDiscId, weekStart]);

  const loadBookings = useCallback(async () => {
    const qs = bookingsDiscFilter ? `?discipline_id=${bookingsDiscFilter}` : "";
    const { data } = await api.get(`/admin/bookings${qs}`);
    setBookings(data);
  }, [bookingsDiscFilter]);

  const loadAttBookings = useCallback(async () => {
    if (!attDiscId) return;
    const { data } = await api.get(`/admin/bookings?discipline_id=${attDiscId}`);
    setAttBookings(data);
  }, [attDiscId]);

  useEffect(() => {
    loadDisciplines();
    loadRooms();
    api.get("/admin/lti-config").then(({ data }) => setLtiConfig(data)).catch(() => {});
  }, []);
  useEffect(() => { loadSlots(); }, [selectedDiscId, weekStart]);
  useEffect(() => { if (tab === "bookings") loadBookings(); }, [tab, bookingsDiscFilter]);
  useEffect(() => { if (tab === "attendance") loadAttBookings(); }, [tab, attDiscId]);

  async function handleCreateDisc(e) {
    e.preventDefault();
    setFormErr(null);
    setFormLoading(true);
    try {
      await api.post("/admin/disciplines", {
        ...form,
        required_visits: Number(form.required_visits),
        room_id: Number(form.room_id),
      });
      setForm((f) => ({ name: "", track: "robotics", semester: "autumn", date_from: "", date_to: "", required_visits: 24, room_id: f.room_id, enabled_pairs: [1,2,3,4,5], enabled_days: [0,1,2,3,4] }));
      await loadDisciplines();
    } catch (e) {
      setFormErr(e.response?.data?.detail || "Ошибка создания");
    } finally {
      setFormLoading(false);
    }
  }

  async function handleDeleteDisc(id) {
    if (!confirm("Удалить дисциплину? Все слоты и записи будут удалены.")) return;
    await api.delete(`/admin/disciplines/${id}`);
    if (selectedDiscId === id) setSelectedDiscId(null);
    await loadDisciplines();
  }

  async function handleToggleBlock(slotId) {
    await api.patch(`/slots/${slotId}/block`);
    await loadSlots();
  }

  async function handleMarkAttended(bookingId, value) {
    const attended = value === "" ? null : value === "true";
    const { data: updated } = await api.patch(`/admin/bookings/${bookingId}/attend`, { attended });
    setBookings((prev) => prev.map((b) => b.id === bookingId ? updated : b));
  }

  function toggleSort(col) {
    if (sortCol === col) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else { setSortCol(col); setSortDir("asc"); }
  }

  function sortIndicator(col) {
    if (sortCol !== col) return " ↕";
    return sortDir === "asc" ? " ↑" : " ↓";
  }

  async function handleExport() {
    const resp = await api.get("/admin/bookings/export", { responseType: "blob" });
    const url = URL.createObjectURL(resp.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "bookings.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  const tabStyle = (t) => ({
    padding: "8px 20px", border: "none",
    borderBottom: tab === t ? "2px solid #4f46e5" : "2px solid transparent",
    background: "none", cursor: "pointer",
    fontWeight: tab === t ? 700 : 400,
    color: tab === t ? "#4f46e5" : "#64748b",
    fontSize: 14,
  });

  const weekDays = Array.from({ length: 5 }, (_, i) => addDays(weekStart, i));
  const slotMap = {};
  for (const s of slots) slotMap[`${s.date}_${s.pair_number}`] = s;

  // ── Attendance matrix helpers ─────────────────────────────────────────────
  const activeAttBookings = attBookings.filter((b) => b.status === "active");
  const attDates = [...new Set(activeAttBookings.map((b) => b.slot_date))].sort();
  const attStudents = [
    ...new Map(activeAttBookings.map((b) => [b.moodle_user_id, b])).values(),
  ];
  const attMatrix = {};
  for (const b of activeAttBookings) {
    if (!attMatrix[b.moodle_user_id]) attMatrix[b.moodle_user_id] = {};
    if (!attMatrix[b.moodle_user_id][b.slot_date]) attMatrix[b.moodle_user_id][b.slot_date] = [];
    attMatrix[b.moodle_user_id][b.slot_date].push(b);
  }

  return (
    <div style={{ maxWidth: 1060, margin: "0 auto", padding: "24px 16px" }}>
      <h1 style={{ fontSize: 20, marginBottom: 4 }}>Панель преподавателя</h1>
      <p style={{ color: "#64748b", marginBottom: 20, fontSize: 14 }}>{user.name}</p>

      <div style={{ borderBottom: "1px solid #e2e8f0", marginBottom: 24 }}>
        <button style={tabStyle("disciplines")} onClick={() => setTab("disciplines")}>Дисциплины</button>
        <button style={tabStyle("slots")} onClick={() => setTab("slots")}>Слоты</button>
        <button style={tabStyle("bookings")} onClick={() => setTab("bookings")}>Все записи</button>
        <button style={tabStyle("attendance")} onClick={() => setTab("attendance")}>Посещаемость</button>
      </div>

      {/* ── Дисциплины ── */}
      {tab === "disciplines" && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 32 }}>
          <div>
            <h2 style={{ fontSize: 15, marginBottom: 14 }}>Добавить дисциплину</h2>
            <form onSubmit={handleCreateDisc} style={{ display: "grid", gap: 10 }}>
              <input
                placeholder="Название дисциплины"
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                required style={inp}
              />
              <select value={form.track} onChange={(e) => setForm((f) => ({ ...f, track: e.target.value }))} style={inp}>
                {TRACKS.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
              </select>
              <select value={form.semester} onChange={(e) => setForm((f) => ({ ...f, semester: e.target.value }))} style={inp}>
                {SEMESTERS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
              </select>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                <div>
                  <label style={{ fontSize: 12, color: "#64748b" }}>Дата начала</label>
                  <input type="date" value={form.date_from} onChange={(e) => setForm((f) => ({ ...f, date_from: e.target.value }))} required style={{ ...inp, width: "100%", boxSizing: "border-box" }} />
                </div>
                <div>
                  <label style={{ fontSize: 12, color: "#64748b" }}>Дата окончания</label>
                  <input type="date" value={form.date_to} onChange={(e) => setForm((f) => ({ ...f, date_to: e.target.value }))} required style={{ ...inp, width: "100%", boxSizing: "border-box" }} />
                </div>
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                <div>
                  <label style={{ fontSize: 12, color: "#64748b" }}>Обяз. посещений</label>
                  <input type="number" min={1} value={form.required_visits} onChange={(e) => setForm((f) => ({ ...f, required_visits: e.target.value }))} required style={{ ...inp, width: "100%", boxSizing: "border-box" }} />
                </div>
                <div>
                  <label style={{ fontSize: 12, color: "#64748b" }}>Аудитория</label>
                  <select value={form.room_id} onChange={(e) => setForm((f) => ({ ...f, room_id: e.target.value }))} required style={{ ...inp, width: "100%", boxSizing: "border-box" }}>
                    {rooms.map((r) => <option key={r.id} value={r.id}>{r.name} (до {r.capacity} чел.)</option>)}
                  </select>
                </div>
              </div>
              {/* Пары */}
              <div>
                <div style={{ fontSize: 12, color: "#64748b", marginBottom: 6 }}>Пары</div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {PAIR_OPTIONS.map(({ n, label }) => (
                    <label key={n} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 12, cursor: "pointer",
                      padding: "4px 8px", border: `1px solid ${form.enabled_pairs.includes(n) ? "#4f46e5" : "#cbd5e1"}`,
                      borderRadius: 6, background: form.enabled_pairs.includes(n) ? "#eef2ff" : "#fff",
                      color: form.enabled_pairs.includes(n) ? "#4f46e5" : "#64748b" }}>
                      <input type="checkbox" checked={form.enabled_pairs.includes(n)}
                        onChange={() => togglePair(n)} style={{ display: "none" }} />
                      {label}
                    </label>
                  ))}
                </div>
              </div>
              {/* Дни недели */}
              <div>
                <div style={{ fontSize: 12, color: "#64748b", marginBottom: 6 }}>Дни недели</div>
                <div style={{ display: "flex", gap: 6 }}>
                  {DAY_OPTIONS.map(({ n, label }) => (
                    <label key={n} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 13, cursor: "pointer",
                      padding: "4px 12px", border: `1px solid ${form.enabled_days.includes(n) ? "#4f46e5" : "#cbd5e1"}`,
                      borderRadius: 6, background: form.enabled_days.includes(n) ? "#eef2ff" : "#fff",
                      color: form.enabled_days.includes(n) ? "#4f46e5" : "#64748b", fontWeight: 500 }}>
                      <input type="checkbox" checked={form.enabled_days.includes(n)}
                        onChange={() => toggleDay(n)} style={{ display: "none" }} />
                      {label}
                    </label>
                  ))}
                </div>
              </div>
              {formErr && <p style={{ color: "#ef4444", fontSize: 13 }}>{formErr}</p>}
              <button
                type="submit" disabled={formLoading || form.enabled_pairs.length === 0 || form.enabled_days.length === 0}
                style={{ ...inp, background: "#4f46e5", color: "#fff", fontWeight: 600, cursor: "pointer" }}
              >
                {formLoading ? "Создаём..." : `Создать (${form.enabled_days.length} дн. × ${form.enabled_pairs.length} пар)`}
              </button>
            </form>
          </div>

          <div>
            <h2 style={{ fontSize: 15, marginBottom: 14 }}>Дисциплины ({disciplines.length})</h2>
            {disciplines.length === 0 && <p style={{ color: "#64748b" }}>Нет дисциплин</p>}
            {disciplines.map((d) => (
              <div key={d.id} style={{ border: "1px solid #e2e8f0", borderRadius: 8, padding: "10px 14px", background: "#fff", marginBottom: 8 }}>
                <div style={{ display: "flex", alignItems: "flex-start", gap: 8 }}>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 600, fontSize: 14 }}>{d.name}</div>
                    <div style={{ fontSize: 12, color: "#64748b", marginTop: 2 }}>
                      {TRACKS.find((t) => t.value === d.track)?.label} · {SEMESTERS.find((s) => s.value === d.semester)?.label}
                    </div>
                    <div style={{ fontSize: 12, color: "#64748b" }}>
                      {d.date_from} — {d.date_to} · {d.required_visits} посещ.
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 6, marginTop: 4, flexWrap: "wrap" }}>
                      <CopyBadge text={`discipline_id=${d.id}`} />
                      <button
                        onClick={() => setExpandedMoodle(expandedMoodle === d.id ? null : d.id)}
                        style={{ fontSize: 11, padding: "2px 8px", border: "1px solid #cbd5e1", borderRadius: 4,
                          background: expandedMoodle === d.id ? "#eef2ff" : "#f8fafc",
                          color: expandedMoodle === d.id ? "#4f46e5" : "#64748b", cursor: "pointer" }}
                      >
                        {expandedMoodle === d.id ? "Moodle ▲" : "Moodle ▼"}
                      </button>
                    </div>
                    {expandedMoodle === d.id && ltiConfig && (
                      <div style={{ marginTop: 8, padding: "10px 12px", background: "#f8fafc",
                        border: "1px solid #e2e8f0", borderRadius: 8, fontSize: 12 }}>
                        <div style={{ fontWeight: 600, marginBottom: 8, color: "#374151" }}>
                          Добавить элемент → Внешний инструмент → Настроить вручную
                        </div>
                        {[
                          { label: "URL инструмента",     value: ltiConfig.launch_url },
                          { label: "Версия LTI",          value: "LTI 1.0/1.1", noCopy: true },
                          { label: "Ключ клиента",        value: ltiConfig.consumer_key },
                          { label: "Секретный ключ",      value: ltiConfig.consumer_secret },
                          { label: "Пользовательские параметры", value: `discipline_id=${d.id}` },
                        ].map(({ label, value, noCopy }) => (
                          <div key={label} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                            <span style={{ color: "#64748b", minWidth: 190 }}>{label}:</span>
                            <code style={{ flex: 1, background: "#fff", border: "1px solid #e2e8f0",
                              borderRadius: 4, padding: "2px 6px", fontSize: 11, wordBreak: "break-all" }}>
                              {value}
                            </code>
                            {!noCopy && <CopyBtn value={value} label="Копировать" />}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                  <button
                    onClick={() => handleDeleteDisc(d.id)}
                    style={{ ...inp, cursor: "pointer", color: "#ef4444", borderColor: "#ef4444", fontSize: 11, padding: "4px 10px" }}
                  >
                    Удалить
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Слоты ── */}
      {tab === "slots" && (
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16, flexWrap: "wrap" }}>
            <select
              value={selectedDiscId || ""}
              onChange={(e) => setSelectedDiscId(Number(e.target.value))}
              style={{ ...inp, minWidth: 260 }}
            >
              {disciplines.length === 0 && <option value="">— нет дисциплин —</option>}
              {disciplines.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
            <button onClick={() => setWeekStart(addDays(weekStart, -7))} style={{ ...inp, cursor: "pointer" }}>← Пред.</button>
            <span style={{ fontWeight: 600, fontSize: 14 }}>
              {formatDate(weekStart)} — {formatDate(addDays(weekStart, 4))}
            </span>
            <button onClick={() => setWeekStart(addDays(weekStart, 7))} style={{ ...inp, cursor: "pointer" }}>След. →</button>
          </div>

          {disciplines.length === 0
            ? <p style={{ color: "#64748b" }}>Создайте дисциплину во вкладке «Дисциплины»</p>
            : (
              <div style={{ overflowX: "auto" }}>
                <table style={{ borderCollapse: "separate", borderSpacing: 4, width: "100%" }}>
                  <thead>
                    <tr>
                      <th style={{ width: 130, fontSize: 12, color: "#94a3b8", textAlign: "left", paddingBottom: 6 }}>Пара</th>
                      {weekDays.map((d, i) => (
                        <th key={i} style={{ fontSize: 12, color: "#475569", textAlign: "center", paddingBottom: 6 }}>
                          {DAY_NAMES[i]}<br />
                          <span style={{ fontWeight: 400, color: "#94a3b8" }}>{formatDate(d)}</span>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {(() => {
                      const usedPairs = [...new Set(slots.map((s) => s.pair_number))].sort((a, b) => a - b);
                      const pairList = usedPairs.length > 0 ? usedPairs : Object.keys(PAIR_LABELS).map(Number);
                      return pairList.map((pair) => (
                        <tr key={pair}>
                          <td style={{ fontSize: 12, color: "#64748b", verticalAlign: "middle" }}>
                            {PAIR_LABELS[pair]}
                          </td>
                          {weekDays.map((d, di) => {
                            const key = `${toIso(d)}_${pair}`;
                            const slot = slotMap[key];
                            return (
                              <td key={di} style={{ textAlign: "center" }}>
                                {slot ? (
                                  <button
                                    onClick={() => handleToggleBlock(slot.id)}
                                    title={slot.is_blocked ? "Разблокировать" : "Заблокировать"}
                                    style={{
                                      width: "100%", minHeight: 48, borderRadius: 8,
                                      border: "1px solid #e2e8f0",
                                      background: slot.is_blocked ? "#fef9c3" : "#f0fdf4",
                                      color: slot.is_blocked ? "#854d0e" : "#15803d",
                                      fontSize: 12, fontWeight: 600, cursor: "pointer",
                                    }}
                                  >
                                    {slot.is_blocked ? "🔒" : `${slot.booked_count}/${slot.capacity}`}
                                  </button>
                                ) : (
                                  <div style={{ minHeight: 48, background: "#f8fafc", borderRadius: 8, border: "1px dashed #e2e8f0" }} />
                                )}
                              </td>
                            );
                          })}
                        </tr>
                      ));
                    })()}
                  </tbody>
                </table>
              </div>
            )
          }
          <p style={{ fontSize: 12, color: "#94a3b8", marginTop: 12 }}>
            Нажмите на ячейку чтобы заблокировать/разблокировать слот. При блокировке все записи на слот автоматически отменяются.
          </p>
        </div>
      )}

      {/* ── Все записи ── */}
      {tab === "bookings" && (
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 16, flexWrap: "wrap" }}>
            <select
              value={bookingsDiscFilter}
              onChange={(e) => { setBookingsDiscFilter(e.target.value); }}
              style={{ ...inp, minWidth: 200 }}
            >
              <option value="">Все дисциплины</option>
              {disciplines.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
            <input
              type="date"
              value={bookingsDateFilter}
              onChange={(e) => setBookingsDateFilter(e.target.value)}
              style={{ ...inp }}
              title="Фильтр по дате"
            />
            <input
              type="text"
              placeholder="Поиск по имени / email"
              value={bookingsNameFilter}
              onChange={(e) => setBookingsNameFilter(e.target.value)}
              style={{ ...inp, minWidth: 200 }}
            />
            {(bookingsDateFilter || bookingsNameFilter || bookingsDiscFilter) && (
              <button
                onClick={() => { setBookingsDateFilter(""); setBookingsNameFilter(""); setBookingsDiscFilter(""); }}
                style={{ ...inp, cursor: "pointer", color: "#64748b", fontSize: 12 }}
              >
                Сбросить
              </button>
            )}
            <button
              onClick={() => setHideCancel((v) => !v)}
              style={{ ...inp, cursor: "pointer", fontSize: 12,
                background: hideCancel ? "#4f46e5" : "#fff",
                color: hideCancel ? "#fff" : "#64748b" }}
            >
              {hideCancel ? "Показать отменённые" : "Скрыть отменённые"}
            </button>
            <button
              onClick={handleExport}
              style={{ ...inp, cursor: "pointer", background: "#0f172a", color: "#fff", fontSize: 12, marginLeft: "auto" }}
            >
              Экспорт CSV
            </button>
          </div>
          {(() => {
            const attendedOrder = (v) => v === true ? 2 : v === false ? 1 : 0;
            const filtered = bookings
              .filter((b) => {
                if (hideCancel && b.status !== "active") return false;
                if (bookingsDateFilter && b.slot_date !== bookingsDateFilter) return false;
                if (bookingsNameFilter) {
                  const q = bookingsNameFilter.toLowerCase();
                  const name = (b.user_fullname || b.moodle_user_id || "").toLowerCase();
                  const email = (b.user_email || "").toLowerCase();
                  if (!name.includes(q) && !email.includes(q)) return false;
                }
                return true;
              })
              .sort((a, b) => {
                let av, bv;
                if (sortCol === "slot_date")    { av = a.slot_date;    bv = b.slot_date; }
                else if (sortCol === "pair_number") { av = a.pair_number; bv = b.pair_number; }
                else if (sortCol === "status")  { av = a.status;       bv = b.status; }
                else if (sortCol === "attended") { av = attendedOrder(a.attended); bv = attendedOrder(b.attended); }
                else { av = a.slot_date; bv = b.slot_date; }
                if (av < bv) return sortDir === "asc" ? -1 : 1;
                if (av > bv) return sortDir === "asc" ? 1 : -1;
                return 0;
              });
            const thSort = (col, label) => (
              <th
                key={col}
                onClick={() => toggleSort(col)}
                style={{ padding: "8px 10px", textAlign: "left", borderBottom: "1px solid #e2e8f0",
                  whiteSpace: "nowrap", cursor: "pointer", userSelect: "none",
                  color: sortCol === col ? "#4f46e5" : "inherit" }}
              >
                {label}{sortIndicator(col)}
              </th>
            );
            return (
          <>
          <div style={{ fontSize: 13, color: "#64748b", marginBottom: 8 }}>
            Показано: {filtered.length} из {bookings.length}
          </div>
          {filtered.length === 0 && <p style={{ color: "#64748b" }}>Нет записей</p>}
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
              <thead>
                <tr style={{ background: "#f8fafc" }}>
                  {thSort("slot_date", "Дата")}
                  {thSort("pair_number", "Пара")}
                  <th style={{ padding: "8px 10px", textAlign: "left", borderBottom: "1px solid #e2e8f0", whiteSpace: "nowrap" }}>Аудитория</th>
                  <th style={{ padding: "8px 10px", textAlign: "left", borderBottom: "1px solid #e2e8f0", whiteSpace: "nowrap" }}>Дисциплина</th>
                  <th style={{ padding: "8px 10px", textAlign: "left", borderBottom: "1px solid #e2e8f0", whiteSpace: "nowrap" }}>Студент</th>
                  <th style={{ padding: "8px 10px", textAlign: "left", borderBottom: "1px solid #e2e8f0", whiteSpace: "nowrap" }}>Email</th>
                  {thSort("status", "Статус")}
                  {thSort("attended", "Посещение")}
                </tr>
              </thead>
              <tbody>
                {filtered.map((b) => (
                  <tr key={b.id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                    <td style={{ padding: "7px 10px", whiteSpace: "nowrap" }}>{b.slot_date}</td>
                    <td style={{ padding: "7px 10px", whiteSpace: "nowrap" }}>{b.pair_number} пара</td>
                    <td style={{ padding: "7px 10px" }}>{b.room_name || "—"}</td>
                    <td style={{ padding: "7px 10px" }}>{b.discipline_name || "—"}</td>
                    <td style={{ padding: "7px 10px" }}>{b.user_fullname || b.moodle_user_id}</td>
                    <td style={{ padding: "7px 10px", color: "#64748b" }}>{b.user_email}</td>
                    <td style={{ padding: "7px 10px" }}>
                      <span style={{ color: b.status === "active" ? "#16a34a" : "#94a3b8" }}>{b.status === "active" ? "активна" : "отменена"}</span>
                    </td>
                    <td style={{ padding: "7px 10px" }}>
                      {b.status === "active" ? (
                        <select
                          value={b.attended === null || b.attended === undefined ? "" : b.attended ? "true" : "false"}
                          onChange={(e) => handleMarkAttended(b.id, e.target.value)}
                          style={{ padding: "4px 6px", border: "1px solid #cbd5e1", borderRadius: 4, fontSize: 12,
                            color: b.attended === true ? "#16a34a" : b.attended === false ? "#dc2626" : "#64748b" }}
                        >
                          <option value="">— не отмечено</option>
                          <option value="true">✓ Посетил</option>
                          <option value="false">✗ Не пришёл</option>
                        </select>
                      ) : (
                        <span style={{ color: "#cbd5e1", fontSize: 12 }}>—</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </>
          );
          })()}
        </div>
      )}

      {/* ── Посещаемость (матрица) ── */}
      {tab === "attendance" && (
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 20 }}>
            <select
              value={attDiscId || ""}
              onChange={(e) => setAttDiscId(Number(e.target.value) || null)}
              style={{ ...inp, minWidth: 280 }}
            >
              <option value="">— выберите дисциплину —</option>
              {disciplines.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </div>

          {!attDiscId && (
            <p style={{ color: "#94a3b8" }}>Выберите дисциплину для отображения ведомости</p>
          )}

          {attDiscId && attDates.length === 0 && (
            <p style={{ color: "#94a3b8" }}>Нет активных записей по этой дисциплине</p>
          )}

          {attDiscId && attDates.length > 0 && (
            <div style={{ overflowX: "auto" }}>
              <table style={{ borderCollapse: "collapse", fontSize: 13 }}>
                <thead>
                  <tr style={{ background: "#f8fafc" }}>
                    <th style={{
                      padding: "8px 14px", textAlign: "left", borderBottom: "1px solid #e2e8f0",
                      position: "sticky", left: 0, background: "#f8fafc", zIndex: 1, minWidth: 180,
                    }}>
                      Студент
                    </th>
                    {attDates.map((d) => (
                      <th key={d} style={{ padding: "8px 10px", textAlign: "center", borderBottom: "1px solid #e2e8f0", fontWeight: 500, whiteSpace: "nowrap" }}>
                        {d.slice(5).replace("-", ".")}
                      </th>
                    ))}
                    <th style={{ padding: "8px 14px", textAlign: "center", borderBottom: "1px solid #e2e8f0", fontWeight: 600, borderLeft: "2px solid #e2e8f0" }}>
                      Итого
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {attStudents.map((s) => {
                    const sBookings = activeAttBookings.filter((b) => b.moodle_user_id === s.moodle_user_id);
                    const totalAttended = sBookings.filter((b) => b.attended === true).length;
                    return (
                      <tr key={s.moodle_user_id} style={{ borderBottom: "1px solid #f1f5f9" }}>
                        <td style={{
                          padding: "8px 14px", position: "sticky", left: 0, background: "#fff",
                          borderRight: "1px solid #e2e8f0",
                        }}>
                          <div style={{ fontWeight: 500 }}>{s.user_fullname || s.moodle_user_id}</div>
                          <div style={{ fontSize: 11, color: "#94a3b8" }}>{s.user_email}</div>
                        </td>
                        {attDates.map((d) => {
                          const cell = (attMatrix[s.moodle_user_id] || {})[d] || [];
                          if (cell.length === 0) {
                            return <td key={d} style={{ textAlign: "center", color: "#e2e8f0", padding: "8px" }}>—</td>;
                          }
                          const attended = cell.filter((b) => b.attended === true).length;
                          const notMarked = cell.every((b) => b.attended === null || b.attended === undefined);
                          const bg = notMarked ? "#fff"
                            : attended === cell.length ? "#f0fdf4"
                            : attended > 0 ? "#fef9c3"
                            : "#fef2f2";
                          const color = notMarked ? "#64748b"
                            : attended === cell.length ? "#15803d"
                            : attended > 0 ? "#854d0e"
                            : "#b91c1c";
                          return (
                            <td key={d} style={{ textAlign: "center", padding: "8px", background: bg }}>
                              <span style={{ fontWeight: 600, color }}>{attended}/{cell.length}</span>
                            </td>
                          );
                        })}
                        <td style={{ textAlign: "center", padding: "8px 14px", fontWeight: 700, borderLeft: "2px solid #e2e8f0" }}>
                          {totalAttended}/{sBookings.length}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
              <p style={{ fontSize: 12, color: "#94a3b8", marginTop: 10 }}>
                Ячейка: посетил / записано. Отметку посещения ставьте во вкладке «Все записи».
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
