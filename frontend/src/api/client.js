import axios from "axios";
import { API_BASE_URL } from "../config/env";
import { tokenStorage } from "./tokenStorage";

let unauthorizedHandler = null;
let forbiddenHandler = null;

export function registerAuthHandlers({ onUnauthorized, onForbidden }) {
  unauthorizedHandler = onUnauthorized || null;
  forbiddenHandler = onForbidden || null;
}

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

let refreshPromise = null;

apiClient.interceptors.request.use((config) => {
  const token = tokenStorage.getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const status = error.response?.status;

    if (status === 403 && forbiddenHandler) {
      forbiddenHandler(
        error.response?.data?.detail ||
          "Access forbidden: your role does not permit this action."
      );
    }

    if (
      status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes("/auth/token/")
    ) {
      const refresh = tokenStorage.getRefreshToken();
      if (!refresh) {
        tokenStorage.clearTokens();
        if (unauthorizedHandler) unauthorizedHandler();
        return Promise.reject(error);
      }

      originalRequest._retry = true;

      try {
        if (!refreshPromise) {
          refreshPromise = axios
            .post(`${API_BASE_URL}/auth/token/refresh/`, { refresh })
            .then((res) => {
              const newAccess = res.data.access;
              tokenStorage.setTokens(newAccess, res.data.refresh || refresh);
              return newAccess;
            })
            .finally(() => {
              refreshPromise = null;
            });
        }

        const newAccessToken = await refreshPromise;
        originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        tokenStorage.clearTokens();
        if (unauthorizedHandler) unauthorizedHandler();
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export function extractApiError(error, fallback = "An unexpected error occurred.") {
  const data = error?.response?.data;
  if (!data) return error?.message || fallback;
  if (typeof data === "string") return data;
  if (data.detail) return data.detail;
  if (typeof data === "object") {
    const firstKey = Object.keys(data)[0];
    if (firstKey) {
      const val = data[firstKey];
      return Array.isArray(val) ? `${firstKey}: ${val[0]}` : `${firstKey}: ${val}`;
    }
  }
  return fallback;
}

export default apiClient;
