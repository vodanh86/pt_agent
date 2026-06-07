import axios from "axios";

const api = axios.create({ baseURL: "/api" });

export const clients = {
  list: () => api.get("/clients").then((r) => r.data),
  get: (id: string) => api.get(`/clients/${id}`).then((r) => r.data),
  create: (data: object) => api.post("/clients", data).then((r) => r.data),
  update: (id: string, data: object) => api.patch(`/clients/${id}`, data).then((r) => r.data),
  measurements: (id: string) => api.get(`/clients/${id}/measurements`).then((r) => r.data),
  addMeasurement: (id: string, data: object) => api.post(`/clients/${id}/measurements`, data).then((r) => r.data),
};

export const checklist = {
  get: (date?: string) => api.get("/checklist", { params: { check_date: date } }).then((r) => r.data),
  update: (clientId: string, data: object, date?: string) =>
    api.patch(`/checklist/${clientId}`, data, { params: { check_date: date } }).then((r) => r.data),
};

export const cronLogs = {
  list: (params?: object) => api.get("/cron-logs", { params }).then((r) => r.data),
};

export const messages = {
  send: (clientId: string, message: string) => api.post("/messages/send", { client_id: clientId, message }).then((r) => r.data),
  templates: () => api.get("/messages/templates").then((r) => r.data),
  createTemplate: (data: object) => api.post("/messages/templates", data).then((r) => r.data),
  updateTemplate: (id: number, data: object) => api.patch(`/messages/templates/${id}`, data).then((r) => r.data),
};

export const jobs = {
  list: () => api.get("/jobs").then((r) => r.data),
  run: (jobType: string) => api.post(`/jobs/run/${jobType}`).then((r) => r.data),
};

export const reports = {
  summary: (date?: string) => api.get("/reports/summary", { params: { ref_date: date } }).then((r) => r.data),
  exportExcel: (date?: string) =>
    api.get("/reports/export/excel", { params: { ref_date: date }, responseType: "blob" }).then((r) => r.data),
};

export default api;
