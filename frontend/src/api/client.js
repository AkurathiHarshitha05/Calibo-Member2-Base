const API_BASE = import.meta.env.VITE_API_URL || "";

export class ApiError extends Error {
  constructor(message, status, details = []) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

function extractErrorMessage(payload, fallback) {
  if (!payload) return fallback;
  if (Array.isArray(payload.details) && payload.details.length > 0) {
    return payload.details
      .map((d) => (d.field ? `${d.field}: ${d.message}` : d.message))
      .join(" | ");
  }
  return payload.error || payload.msg || fallback;
}

let refreshPromise = null;

async function tryRefreshToken() {
  const refreshToken = localStorage.getItem("refresh_token");
  if (!refreshToken) return null;

  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE}/api/auth/refresh`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${refreshToken}`,
      },
    })
      .then(async (res) => {
        if (!res.ok) return null;
        const data = await res.json();
        localStorage.setItem("access_token", data.access_token);
        if (data.refresh_token) {
          localStorage.setItem("refresh_token", data.refresh_token);
        }
        return data.access_token;
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

export async function apiRequest(path, options = {}, retryOn401 = true) {
  const token = localStorage.getItem("access_token");
  const headers = {
    ...(options.body ? { "Content-Type": "application/json" } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && retryOn401 && !path.startsWith("/api/auth/")) {
    const newToken = await tryRefreshToken();
    if (newToken) {
      return apiRequest(path, options, false);
    }
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user_email");
    window.dispatchEvent(new Event("auth:expired"));
  }

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    payload = await response.json();
  }

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(payload, `Request failed (${response.status})`),
      response.status,
      payload?.details || []
    );
  }

  return payload;
}

export const authApi = {
  login: (email, password) =>
    apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
};

export const batchesApi = {
  list: ({ page = 1, size = 20, status = "", course_name = "" } = {}) => {
    const params = new URLSearchParams({ page: String(page), size: String(size) });
    if (status) params.set("status", status);
    if (course_name) params.set("course_name", course_name);
    return apiRequest(`/api/admin/batches?${params.toString()}`);
  },
  create: (data) =>
    apiRequest("/api/admin/batches", { method: "POST", body: JSON.stringify(data) }),
  update: (id, data) =>
    apiRequest(`/api/admin/batches/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
};

export const trainersApi = {
  list: ({ page = 1, size = 20 } = {}) => {
    const params = new URLSearchParams({ page: String(page), size: String(size) });
    return apiRequest(`/api/admin/trainers?${params.toString()}`);
  },
  create: (data) =>
    apiRequest("/api/admin/trainers", { method: "POST", body: JSON.stringify(data) }),
  update: (id, data) =>
    apiRequest(`/api/admin/trainers/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  toggleStatus: (id, is_active) =>
    apiRequest(`/api/admin/trainers/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ is_active }),
    }),
  assignBatches: (id, batch_ids) =>
    apiRequest(`/api/admin/trainers/${id}/batches`, {
      method: "POST",
      body: JSON.stringify({ batch_ids }),
    }),
};

export const learnersApi = {
  list: ({ page = 1, size = 20 } = {}) => {
    const params = new URLSearchParams({ page: String(page), size: String(size) });
    return apiRequest(`/api/admin/learners?${params.toString()}`);
  },
  create: (data) =>
    apiRequest("/api/admin/learners", { method: "POST", body: JSON.stringify(data) }),
  update: (id, data) =>
    apiRequest(`/api/admin/learners/${id}`, { method: "PATCH", body: JSON.stringify(data) }),
  toggleStatus: (id, is_active) =>
    apiRequest(`/api/admin/learners/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ is_active }),
    }),
  assignBatch: (id, batch_id) =>
    apiRequest(`/api/admin/learners/${id}/batch`, {
      method: "POST",
      body: JSON.stringify({ batch_id }),
    }),
  transferBatch: (id, new_batch_id) =>
    apiRequest(`/api/admin/learners/${id}/transfer`, {
      method: "PUT",
      body: JSON.stringify({ new_batch_id }),
    }),
};
