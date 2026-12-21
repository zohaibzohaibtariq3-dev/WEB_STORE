const ENV_BASE = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
const BASE = ENV_BASE || (import.meta.env.DEV ? "http://127.0.0.1:8000/api/v1" : "/api/v1");

export const API_ORIGIN = BASE.replace(/\/api\/v1$/, "");

export function resolveMediaUrl(url) {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("data:") || url.startsWith("blob:")) return url;
  return `${API_ORIGIN}${url.startsWith("/") ? "" : "/"}${url}`;
}

export const getToken = () => sessionStorage.getItem("afriva_admin_access");
export const getRefreshToken = () => sessionStorage.getItem("afriva_admin_refresh");

export function setTokens(data) {
  if (data?.access_token) sessionStorage.setItem("afriva_admin_access", data.access_token);
  if (data?.refresh_token) sessionStorage.setItem("afriva_admin_refresh", data.refresh_token);
}

export function clearTokens() {
  sessionStorage.removeItem("afriva_admin_access");
  sessionStorage.removeItem("afriva_admin_refresh");
}

function describeError(data, status) {
  const err = data?.error;
  if (err) {
    const details = Array.isArray(err.details)
      ? err.details.map((d) => (typeof d === "string" ? d : d?.message || d?.msg || "")).filter(Boolean).join(" ")
      : "";
    return details || err.message || `Request failed (${status})`;
  }
  if (typeof data?.detail === "string") return data.detail;
  if (Array.isArray(data?.detail)) {
    return data.detail.map((d) => d?.msg || d?.message || "").filter(Boolean).join(" ") || `Request failed (${status})`;
  }
  if (data?.message) return data.message;
  return `Request failed (${status})`;
}

function expireSession() {
  clearTokens();
  window.dispatchEvent(new Event("afriva:logout"));
}

let refreshInFlight = null;

export async function refreshAccessToken() {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return null;
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const res = await fetch(`${BASE}/auth/refresh`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
        if (!res.ok) return null;
        const data = await res.json();
        if (!data?.access_token) return null;
        setTokens(data);
        return data.access_token;
      } catch {
        return null;
      } finally {
        refreshInFlight = null;
      }
    })();
  }
  return refreshInFlight;
}

export async function api(path, { method = "GET", body, headers = {}, auth = true, retry = true } = {}) {
  const h = { ...headers };
  const token = getToken();
  if (auth && token) h.Authorization = `Bearer ${token}`;
  const isForm = body instanceof FormData;
  if (body !== undefined && !isForm && !h["Content-Type"]) h["Content-Type"] = "application/json";
  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers: h,
      body: body === undefined ? undefined : isForm ? body : JSON.stringify(body),
    });
  } catch {
    throw new Error("Cannot reach the AFRIVA API. Check your connection and VITE_API_BASE_URL.");
  }
  const raw = await res.text();
  let data;
  try {
    data = raw ? JSON.parse(raw) : null;
  } catch {
    data = raw;
  }
  if (!res.ok) {
    const isAuthPath = path.startsWith("/auth/");
    if (res.status === 401 && auth && retry && !isAuthPath) {
      const next = await refreshAccessToken();
      if (next) return api(path, { method, body, headers, auth, retry: false });
      expireSession();
    } else if (res.status === 401 && auth && !isAuthPath) {
      expireSession();
    }
    throw Object.assign(new Error(describeError(data, res.status)), { status: res.status });
  }
  return data;
}

function xhrUpload(path, formData, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${BASE}${path}`);
    const token = getToken();
    if (token) xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.timeout = 120000;
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) onProgress(Math.min(100, Math.round((e.loaded / e.total) * 100)));
    };
    xhr.onload = () => {
      let data;
      try {
        data = xhr.responseText ? JSON.parse(xhr.responseText) : null;
      } catch {
        data = xhr.responseText;
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        if (onProgress) onProgress(100);
        resolve(data);
      } else {
        reject(Object.assign(new Error(describeError(data, xhr.status)), { status: xhr.status }));
      }
    };
    xhr.onerror = () => reject(new Error("Network error while uploading. Check that the AFRIVA API is reachable."));
    xhr.ontimeout = () => reject(new Error("Upload timed out. Please try again."));
    xhr.send(formData);
  });
}

export async function uploadWithProgress(path, formData, onProgress) {
  try {
    return await xhrUpload(path, formData, onProgress);
  } catch (err) {
    if (err.status === 401) {
      const next = await refreshAccessToken();
      if (next) return xhrUpload(path, formData, onProgress);
      expireSession();
    }
    throw err;
  }
}

export const login = (email, password) =>
  api("/auth/login", { method: "POST", body: { email, password }, auth: false, retry: false });
