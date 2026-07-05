import axios from "axios";

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
});

export const uploadAudio = (file) => {
  const form = new FormData();
  form.append("file", file);
  return api.post("/api/audio/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
};

export const generateDraft = (recordId) =>
  api.post(`/api/records/${recordId}/generate`);

export const getRecord = (recordId) =>
  api.get(`/api/records/${recordId}`);

export const approveRecord = (recordId, approvedRecord, corrections) =>
  api.put(`/api/records/${recordId}/approve`, {
    approved_record: approvedRecord,
    corrections,
  });

export const listRecords = () => api.get("/api/records/");

export const getFhirUrl = (recordId) =>
  `${api.defaults.baseURL}/api/export/${recordId}/fhir`;

export const getPdfUrl = (recordId) =>
  `${api.defaults.baseURL}/api/export/${recordId}/pdf`;
