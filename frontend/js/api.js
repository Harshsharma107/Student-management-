/**
 * API client handling JWT bearer tokens, error extraction, and HTTP helpers.
 */

const TOKEN_STORAGE_KEY = "edupulse_jwt_token";
const USER_STORAGE_KEY = "edupulse_user";

const ApiClient = {
  getToken() {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  },

  setSession(token, user) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  },

  clearSession() {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
  },

  getStoredUser() {
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  },

  async request(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    const token = this.getToken();
    if (token && !options.skipAuth) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    let response;
    try {
      response = await fetch(path, {
        ...options,
        headers,
      });
    } catch {
      throw new Error(
        "Unable to reach the backend API server. Verify FastAPI is running on port 8000 and refresh the page."
      );
    }

    if (response.status === 401 && !options.skipAuth) {
      this.clearSession();
      window.dispatchEvent(new CustomEvent("auth:expired"));
      throw new Error("Session expired. Please sign in again.");
    }

    let data = null;
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      data = await response.json();
    } else {
      data = await response.text();
    }

    if (!response.ok) {
      const msg =
        data?.error?.message ||
        data?.detail ||
        `Request failed with status ${response.status}`;
      throw new Error(msg);
    }

    return data;
  },

  get(path, options = {}) {
    return this.request(path, { method: "GET", ...options });
  },

  post(path, body, options = {}) {
    return this.request(path, {
      method: "POST",
      body: JSON.stringify(body),
      ...options,
    });
  },

  put(path, body, options = {}) {
    return this.request(path, {
      method: "PUT",
      body: JSON.stringify(body),
      ...options,
    });
  },

  delete(path, options = {}) {
    return this.request(path, { method: "DELETE", ...options });
  },
};
