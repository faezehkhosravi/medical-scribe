import axios from "axios";

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      clearAuth();
    }
    return Promise.reject(error);
  }
);

export const clearAuth = () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("role");
  localStorage.removeItem("username");
  localStorage.removeItem("refresh_token");
};

export const decodeJwtPayload = (token) => {
  try {
    if (!token || typeof token !== "string") return null;
    const rawPayload = token.split(".")[1];
    if (!rawPayload) return null;
    const normalized = rawPayload.replace(/-/g, "+").replace(/_/g, "/");
    const padded = normalized.padEnd(Math.ceil(normalized.length / 4) * 4, "=");
    return JSON.parse(atob(padded));
  } catch (e) {
    return null;
  }
};

export const hasValidStoredToken = () => {
  const token = localStorage.getItem("access_token");
  const payload = decodeJwtPayload(token);
  if (!payload || !payload.exp) {
    return false;
  }
  return payload.exp > Math.floor(Date.now() / 1000);
};

export const login = async (username = "clinician", password = "clinician") => {
  clearAuth();
  const response = await api.post("/api/auth/login", { username, password });
  localStorage.setItem("access_token", response.data.access_token);
  localStorage.setItem("refresh_token", response.data.refresh_token);
  localStorage.setItem("role", response.data.role);
  localStorage.setItem("username", response.data.username);
  return response;
};

export const refresh = async () => {
  const refreshToken = localStorage.getItem("refresh_token");
  if (!refreshToken) {
    throw new Error("No refresh token");
  }
  const response = await api.post("/api/auth/refresh", { refresh_token: refreshToken });
  localStorage.setItem("access_token", response.data.access_token);
  localStorage.setItem("refresh_token", response.data.refresh_token);
  localStorage.setItem("role", response.data.role);
  localStorage.setItem("username", response.data.username);
  return response;
};

export const ensureAuth = async () => {
  if (!hasValidStoredToken()) {
    const refreshToken = localStorage.getItem("refresh_token");
    if (refreshToken) {
      try {
        await refresh();
        return;
      } catch (err) {
        clearAuth();
      }
    }
    await login();
  }
};

export const uploadAudio = async (file) => {
  await ensureAuth();
  const form = new FormData();
  form.append("file", file);
  return api.post("/api/audio/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
};

export const generateDraft = async (recordId) => {
  await ensureAuth();
  return api.post(`/api/records/${recordId}/generate`);
};

export const getRecord = async (recordId) => {
  await ensureAuth();
  return api.get(`/api/records/${recordId}`);
};

export const approveRecord = async (recordId, approvedRecord, corrections) => {
  await ensureAuth();
  return api.put(`/api/records/${recordId}/approve`, {
    approved_record: approvedRecord,
    corrections,
  });
};

export const listRecords = async () => {
  await ensureAuth();
  return api.get("/api/records/");
};

export const getFhirUrl = (recordId) =>
  `${api.defaults.baseURL}/api/export/${recordId}/fhir`;

export const getPdfUrl = (recordId) =>
  `${api.defaults.baseURL}/api/export/${recordId}/pdf`;
