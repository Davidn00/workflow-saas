
import axios from "axios";

import type {
  AxiosError,
  InternalAxiosRequestConfig,
} from "axios";

import { tokenStore } from "@/lib/auth/token-store";

// API configuration.
const API_URL = import.meta.env.VITE_API_URL;

if (!API_URL) {
  throw new Error("VITE_API_URL is not configured.");
}

// Active organization is maintained independently of authentication.
let activeOrganizationId: string | null = null;

export function setActiveOrganizationId(
  organizationId: string | null,
): void {
  activeOrganizationId = organizationId;
}

export function getActiveOrganizationId(): string | null {
  return activeOrganizationId;
}

// Locale configuration.
const storedLocale =
  typeof localStorage !== "undefined"
    ? localStorage.getItem("workflow-locale")
    : null;

let activeLocale: "es" | "en" =
  storedLocale === "es" ? "es" : "en";

export function setApiLocale(
  locale: "es" | "en",
): void {
  activeLocale = locale;
}

// Main API client.
export const api = axios.create({
  baseURL: API_URL,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

// Independent client for token refresh requests.
export const refreshClient = axios.create({
  baseURL: API_URL,
  timeout: 15000,
});

// Shared refresh promise prevents concurrent token rotation.
let refreshPromise: Promise<string> | null = null;

// Request interceptor.
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = tokenStore.getAccessToken();

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    config.headers["Accept-Language"] = activeLocale;

    if (activeOrganizationId) {
      config.headers["X-Organization-ID"] =
        activeOrganizationId;
    }

    return config;
  },
);

// Response interceptor.
api.interceptors.response.use(
  (response) => response,

  async (error: AxiosError) => {
    const originalRequest = error.config;

    if (
      !originalRequest ||
      error.response?.status !== 401
    ) {
      return Promise.reject(error);
    }

    const url = originalRequest.url ?? "";

    // Public endpoints must never trigger token refresh.
    const publicEndpoints = [
      "/auth/login",
      "/auth/register",
      "/auth/refresh",
      "/auth/password-reset/request",
      "/auth/password-reset/confirm",
    ];

    if (
      publicEndpoints.some((endpoint) =>
        url.includes(endpoint),
      )
    ) {
      return Promise.reject(error);
    }

    const request =
      originalRequest as InternalAxiosRequestConfig & {
        _retry?: boolean;
      };

    // Prevent infinite retry loops.
    if (request._retry) {
      tokenStore.clear();

      if (typeof window !== "undefined") {
        window.dispatchEvent(
          new Event("workflow:unauthorized"),
        );
      }

      return Promise.reject(error);
    }

    request._retry = true;

    const refreshToken = tokenStore.getRefreshToken();

    if (!refreshToken) {
      tokenStore.clear();

      if (typeof window !== "undefined") {
        window.dispatchEvent(
          new Event("workflow:unauthorized"),
        );
      }

      return Promise.reject(error);
    }

    try {
      // All concurrent requests share the same refresh operation.
      if (!refreshPromise) {
        refreshPromise = refreshClient
          .post("/auth/refresh", {
            refresh_token: refreshToken,
          })
          .then((response) => {
            const data = response.data;

            tokenStore.setAccessToken(
              data.access_token,
            );

            tokenStore.setRefreshToken(
              data.refresh_token,
            );

            return data.access_token as string;
          })
          .finally(() => {
            refreshPromise = null;
          });
      }

      const newAccessToken = await refreshPromise;

      request.headers.Authorization =
        `Bearer ${newAccessToken}`;

      return api(request);
    } catch (refreshError) {
      tokenStore.clear();

      if (typeof window !== "undefined") {
        window.dispatchEvent(
          new Event("workflow:unauthorized"),
        );
      }

      return Promise.reject(refreshError);
    }
  },
);
