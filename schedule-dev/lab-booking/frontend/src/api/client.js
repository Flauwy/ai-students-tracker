import axios from "axios";

const API_BASE = import.meta.env.VITE_API_URL || "";

export const api = axios.create({
  baseURL: `${API_BASE}/api`,
});

// Токен хранится только в памяти (не localStorage)
let _token = null;

export function setToken(token) {
  _token = token;
  api.defaults.headers.common["Authorization"] = `Bearer ${token}`;
}

export function getToken() {
  return _token;
}

export function clearToken() {
  _token = null;
  delete api.defaults.headers.common["Authorization"];
}

// Перехватчик ошибок
api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401) {
      clearToken();
    }
    return Promise.reject(err);
  }
);
