import { useState, useEffect } from "react";
import { setToken } from "./api/client";
import { StudentView } from "./pages/StudentView";
import { InstructorView } from "./pages/InstructorView";

function parseJwt(token) {
  try {
    const encoded = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = encoded.padEnd(Math.ceil(encoded.length / 4) * 4, "=");
    const bytes = Uint8Array.from(atob(padded), (char) => char.charCodeAt(0));
    return JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  } catch {
    return null;
  }
}

export default function App() {
  const [token] = useState(() => new URLSearchParams(window.location.search).get("token"));
  const [user, setUser] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (token) {
      const payload = parseJwt(token);
      if (!payload) {
        setError("Неверный токен. Войдите через Moodle.");
        return;
      }
      setToken(token);
      setUser(payload);
      // Убираем токен из URL (не хранить в истории браузера)
      window.history.replaceState({}, "", window.location.pathname);
    } else {
      setError("Токен не найден. Откройте сервис через Moodle.");
    }
  }, [token]);

  if (error) {
    return (
      <div style={{
        display: "flex", alignItems: "center", justifyContent: "center",
        height: "100vh", flexDirection: "column", gap: 12,
      }}>
        <div style={{ fontSize: 32 }}>🔒</div>
        <p style={{ color: "#64748b", maxWidth: 320, textAlign: "center" }}>{error}</p>
      </div>
    );
  }

  if (!user) {
    return (
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100vh" }}>
        <p style={{ color: "#94a3b8" }}>Загрузка...</p>
      </div>
    );
  }

  return user.role === "instructor"
    ? <InstructorView user={user} />
    : <StudentView user={user} />;
}
