import axios from "axios";

const API_KEY = import.meta.env.VITE_API_KEY || "";

export const api = axios.create({
  baseURL: "",
  headers: { "X-API-Key": API_KEY, "Content-Type": "application/json" },
  timeout: 30000,
});

api.interceptors.response.use(
  r => r,
  err => {
    console.error("API error:", err.response?.data || err.message);
    return Promise.reject(err);
  }
);

export const getBreaks      = (params) => api.get("/v1/breaks", { params }).then(r => r.data);
export const getBreak       = (id)     => api.get(`/v1/breaks/${id}`).then(r => r.data);
export const updateBreak    = (id, d)  => api.patch(`/v1/breaks/${id}`, d).then(r => r.data);
export const escalateBreak  = (id)     => api.post(`/v1/breaks/${id}/escalate`).then(r => r.data);
export const addComment     = (id, d)  => api.post(`/v1/breaks/${id}/comments`, d).then(r => r.data);
export const getComments    = (id)     => api.get(`/v1/breaks/${id}/comments`).then(r => r.data);
export const getClipUrl     = (id)     => api.get(`/v1/video/${id}/clip`).then(r => r.data);
export const extractClip    = (id)     => api.post(`/v1/video/${id}/extract-clip`).then(r => r.data);
export const getShifts      = ()       => api.get("/v1/shifts").then(r => r.data);
export const getShift       = (id)     => api.get(`/v1/shifts/${id}`).then(r => r.data);
export const getTimeline    = (ref, s) => api.get(`/v1/cashiers/${ref}/timeline`, { params: { shift_id: s } }).then(r => r.data);
export const getDashboard   = ()       => api.get("/v1/reports/dashboard").then(r => r.data);
export const getShiftReport = (id)     => api.get(`/v1/reports/shift/${id}`).then(r => r.data);
export const getCashiers    = ()       => api.get("/v1/cashiers").then(r => r.data);
export const getTerminals   = ()       => api.get("/v1/terminals").then(r => r.data);