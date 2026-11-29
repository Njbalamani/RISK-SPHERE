import type { Paginated } from "../types";

const TOKEN_KEY = "risksphere.token";
const ORGANIZATION_KEY = "risksphere.organization";
const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api";

export class ApiError extends Error {
  status: number;
  data: unknown;

  constructor(message: string, status: number, data: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export function getOrganizationSlug(): string | null {
  return localStorage.getItem(ORGANIZATION_KEY);
}

export function setOrganizationSlug(slug: string | null): void {
  if (slug) {
    localStorage.setItem(ORGANIZATION_KEY, slug);
  } else {
    localStorage.removeItem(ORGANIZATION_KEY);
  }
}

function headers(options: RequestInit): Headers {
  const result = new Headers(options.headers);
  const token = getToken();
  const slug = getOrganizationSlug();
  if (token) {
    result.set("Authorization", `Token ${token}`);
  }
  if (slug) {
    result.set("X-Organization-Slug", slug);
  }
  if (!(options.body instanceof FormData) && !result.has("Content-Type")) {
    result.set("Content-Type", "application/json");
  }
  return result;
}

function messageFromData(data: unknown, status: number): string {
  if (typeof data === "string") {
    return data;
  }
  if (data && typeof data === "object") {
    const record = data as Record<string, unknown>;
    const detail = record.detail;
    if (typeof detail === "string") {
      return detail;
    }
    const errors = Object.entries(record)
      .map(([key, value]) => {
        const text = Array.isArray(value) ? value.join(" ") : String(value);
        return `${key}: ${text}`;
      })
      .join(" ");
    if (errors) {
      return errors;
    }
  }
  return `Request failed with status ${status}`;
}

export async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: headers(options),
  });
  if (response.status === 401) {
    setToken(null);
    window.dispatchEvent(new Event("risksphere:unauthorized"));
  }
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json")
    ? await response.json().catch(() => null)
    : await response.text().catch(() => null);
  if (!response.ok) {
    throw new ApiError(messageFromData(data, response.status), response.status, data);
  }
  if (response.status === 204 || data === null || data === "") {
    return undefined as T;
  }
  return data as T;
}

export function get<T>(
  path: string,
  params?: Record<string, string | number | boolean | undefined | null>,
): Promise<T> {
  const query = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      query.set(key, String(value));
    }
  });
  const suffix = query.toString();
  return request<T>(`${path}${suffix ? `?${suffix}` : ""}`);
}

export function post<T>(path: string, body?: unknown): Promise<T> {
  return request<T>(path, {
    method: "POST",
    body: body instanceof FormData ? body : JSON.stringify(body ?? {}),
  });
}

export function patch<T>(path: string, body: unknown): Promise<T> {
  return request<T>(path, {
    method: "PATCH",
    body: body instanceof FormData ? body : JSON.stringify(body),
  });
}

export function remove<T>(path: string): Promise<T> {
  return request<T>(path, { method: "DELETE" });
}

export function list<T>(
  path: string,
  params?: Record<string, string | number | boolean | undefined | null>,
): Promise<Paginated<T>> {
  return get<Paginated<T>>(path, params);
}

export async function downloadFile(path: string, fallbackName: string): Promise<void> {
  const response = await fetch(`${API_BASE}${path}`, { headers: headers({}) });
  if (!response.ok) {
    throw new ApiError("Download failed", response.status, null);
  }
  const disposition = response.headers.get("content-disposition") || "";
  const match = disposition.match(/filename="?([^";]+)"?/i);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = match ? match[1] : fallbackName;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
