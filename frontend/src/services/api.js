/**
 * FinSight AI REST client with JWT Bearer authentication support.
 */

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const API_V1 = `${API_BASE}/api/v1`;

export function getStoredToken() {
  return localStorage.getItem("finsight_token") || "";
}

export function setStoredSession({ access_token, role, email }) {
  localStorage.setItem("finsight_token", access_token);
  localStorage.setItem("finsight_user", JSON.stringify({ role, email }));
}

export function clearStoredSession() {
  localStorage.removeItem("finsight_token");
  localStorage.removeItem("finsight_user");
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem("finsight_user");
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

async function apiRequest(url, options = {}) {
  const token = getStoredToken();
  const isFormData = typeof FormData !== "undefined" && options.body instanceof FormData;
  const headers = {
    ...(options.body && !isFormData ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(url, { ...options, headers });
  if (!response.ok) {
    const errBody = await response.json().catch(() => ({}));
    throw new Error(errBody.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

export const api = {
  health: () => apiRequest(`${API_BASE}/health`),
  getMarketSentiment: (universe = "nifty50") =>
    apiRequest(`${API_BASE}/api/market/sentiment?universe=${encodeURIComponent(universe)}`),
    register: (payload) =>
    apiRequest(`${API_V1}/auth/register`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  requestRegistrationOtp: (payload) =>
    apiRequest(`${API_V1}/auth/register/request-otp`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  verifyRegistrationOtp: (payload) =>
    apiRequest(`${API_V1}/auth/register/verify-otp`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload) =>
    apiRequest(`${API_V1}/auth/login`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  predictFraud: (payload) =>
    apiRequest(`${API_V1}/fraud/predict`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  scoreFraud: (payload) =>
    apiRequest(`${API_BASE}/api/fraud/score`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getFraudAlerts: (limit = 50) =>
    apiRequest(`${API_BASE}/api/fraud/alerts?limit=${limit}`),
  predictStock: (payload) =>
    apiRequest(`${API_V1}/stocks/predict`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getStockPrediction: (symbol = "RELIANCE.NS", days = 5) =>
    apiRequest(
      `${API_BASE}/api/stocks/predict?symbol=${encodeURIComponent(symbol)}&days=${days}`
    ),
  getStockHistory: (symbol = "RELIANCE.NS", days = 90) =>
    apiRequest(
      `${API_BASE}/api/stocks/history?symbol=${encodeURIComponent(symbol)}&days=${days}`
    ),
  assessRisk: (payload) =>
    apiRequest(`${API_V1}/risk/assess`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  scoreCreditRisk: (payload) =>
    apiRequest(`${API_BASE}/api/risk/credit`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  analyzePortfolioRisk: (payload) =>
    apiRequest(`${API_BASE}/api/risk/portfolio`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  analyzeBusiness: (payload) =>
    apiRequest(`${API_V1}/business/analyze`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  fetchBusinessSampleCsv: async () => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/api/business/sample`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new Error(`Sample CSV fetch failed (${res.status})`);
    }
    return res.text();
  },
  uploadBusinessFinancials: (file, companyName = "FinSight Sample Corp") => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("company_name", companyName);
    return apiRequest(`${API_BASE}/api/business/analyze`, {
      method: "POST",
      body: formData,
    });
  },
  getOverallHealthScore: () => apiRequest(`${API_BASE}/api/health-score`),
  getExplainabilitySummary: () => apiRequest(`${API_BASE}/api/explainability/summary`),
  exportReport: async (payload) => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/api/reports/export`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(payload),
    });
    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      throw new Error(errBody.detail || `Report export failed (${res.status})`);
    }
    return res.blob();
  },
  listAdminUsers: () => apiRequest(`${API_V1}/auth/admin/users`),
  getAdminStatus: () => apiRequest(`${API_V1}/auth/admin/status`),
  updateUserRole: (userId, role) =>
    apiRequest(`${API_V1}/auth/admin/users/${userId}/role`, {
      method: "PATCH",
      body: JSON.stringify({ role }),
    }),
};
