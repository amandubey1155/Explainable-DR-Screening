import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("dr_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && window.location.pathname !== "/login") {
      localStorage.removeItem("dr_access_token");
      localStorage.removeItem("dr_user");
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: async (email, password) => {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);
    const { data } = await apiClient.post("/auth/login", form, {
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
    });
    return data;
  },
  me: async () => (await apiClient.get("/auth/me")).data,
  logout: async () => (await apiClient.post("/auth/logout")).data,
  health: async () => (await apiClient.get("/health")).data,
};

export const patientsApi = {
  list: async (search = "") =>
    (await apiClient.get("/patients", { params: search ? { search } : {} })).data,
  get: async (id) => (await apiClient.get(`/patients/${id}`)).data,
  create: async (payload) => (await apiClient.post("/patients", payload)).data,
  update: async (id, payload) => (await apiClient.put(`/patients/${id}`, payload)).data,
};

export const screeningsApi = {
  create: async (patientId, file) => {
    const formData = new FormData();
    formData.append("patient_id", String(patientId));
    formData.append("file", file);
    const { data } = await apiClient.post("/screenings", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },
  list: async (params = {}) => (await apiClient.get("/screenings", { params })).data,
  get: async (id) => (await apiClient.get(`/screenings/${id}`)).data,
  fetchImageBlobUrl: async (relativeApiUrl) => {
    // Strip leading /api/v1 because apiClient.baseURL already includes /api/v1
    const endpoint = relativeApiUrl.replace(/^\/api\/v1/, "");
    const { data } = await apiClient.get(endpoint, { responseType: "blob" });
    return URL.createObjectURL(data);
  },
  downloadPdf: async (screeningId, fileName = `screening_report_${screeningId}.pdf`) => {
    const { data } = await apiClient.get(`/reports/${screeningId}/pdf`, {
      responseType: "blob",
    });
    const url = URL.createObjectURL(data);
    const link = document.createElement("a");
    link.href = url;
    link.download = fileName;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};

export const dashboardApi = {
  summary: async () => (await apiClient.get("/dashboard/summary")).data,
};

export const usersApi = {
  list: async () => (await apiClient.get("/users")).data,
  create: async (payload) => (await apiClient.post("/users", payload)).data,
  update: async (id, payload) => (await apiClient.patch(`/users/${id}`, payload)).data,
};
