import axios from "axios";

const http = axios.create({ baseURL: import.meta.env.VITE_API_URL || "/api", timeout: 30000 });

http.interceptors.request.use((cfg) => {
  const token = localStorage.getItem("sr_token");
  if (token) cfg.headers.Authorization = `Bearer ${token}`;
  return cfg;
});

http.interceptors.response.use(
  (r) => r,
  (err) => {
    const url = err.config?.url || "";
    if (err.response?.status === 401 && !url.includes("/auth/login")) {
      localStorage.removeItem("sr_token");
      localStorage.removeItem("sr_user");
      window.location.assign("/login");
    }
    return Promise.reject(err);
  }
);

export const errMsg = (e) =>
  e?.response?.data?.detail || (e?.code === "ERR_NETWORK" ? "Cannot reach the backend. Is the API running on port 8000?" : e?.message || "Unexpected error");

const get = (u, params) => http.get(u, { params }).then((r) => r.data);
const post = (u, body) => http.post(u, body).then((r) => r.data);
const put = (u, body) => http.put(u, body).then((r) => r.data);

export const api = {
  login: (email, password) => post("/auth/login", { email, password }),
  me: () => get("/auth/me"),
  stats: () => get("/dashboard/stats"),
  activity: () => get("/dashboard/activity"),
  transactions: (params) => get("/transactions", params),
  transaction: (id) => get(`/transactions/${id}`),
  analyze: (body) => post("/fraud/analyze", body),
  accounts: (params) => get("/fraud/accounts", params),
  alerts: (params) => get("/fraud/alerts", params),
  graph: (params) => get("/network/graph", params),
  account: (id) => get(`/network/accounts/${id}`),
  cases: (params) => get("/cases", params),
  openCase: (transaction_id) => post("/cases", { transaction_id }),
  updateCase: (id, body) => put(`/cases/${id}`, body),
  addNote: (id, text) => post(`/cases/${id}/notes`, { text }),
  analytics: () => get("/analytics/overview"),
  riskDistribution: () => get("/analytics/risk-distribution"),
  simSwap: () => post("/simulation/sim-swap"),
  simMule: () => post("/simulation/mule-network"),
  simReset: () => post("/simulation/reset"),
};
