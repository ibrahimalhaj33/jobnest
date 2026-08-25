/*
 * Thin wrapper around fetch for talking to the Django API.
 *
 * It attaches the auth token, turns error responses into an ApiError carrying
 * the field messages the serializers return, and handles the empty bodies that
 * come back from 204 responses.
 */

const BASE_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api';
const TOKEN_KEY = 'jobnest_token';

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

/** Field errors keyed by field name, as returned by DRF serializers. */
export type FieldErrors = Record<string, string[]>;

export class ApiError extends Error {
  status: number;
  fields: FieldErrors;

  constructor(status: number, message: string, fields: FieldErrors = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.fields = fields;
  }
}

/** Pull a readable sentence out of whatever shape the error body has. */
function readErrorBody(body: unknown): { message: string; fields: FieldErrors } {
  if (typeof body === 'string' && body) return { message: body, fields: {} };

  if (body && typeof body === 'object') {
    const record = body as Record<string, unknown>;

    if (typeof record.detail === 'string') {
      return { message: record.detail, fields: {} };
    }

    const fields: FieldErrors = {};
    for (const [key, value] of Object.entries(record)) {
      fields[key] = Array.isArray(value) ? value.map(String) : [String(value)];
    }
    const first = Object.values(fields)[0]?.[0];
    if (first) return { message: first, fields };
  }

  return { message: 'Something went wrong. Please try again.', fields: {} };
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  /** Send as multipart instead of JSON, for CV uploads. */
  formData?: FormData;
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, formData } = options;

  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers.Authorization = `Token ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: formData ?? (body !== undefined ? JSON.stringify(body) : undefined),
    });
  } catch {
    // fetch only rejects when the request never reached the server.
    throw new ApiError(0, 'Cannot reach the server. Is the backend running?');
  }

  if (response.status === 204) return undefined as T;

  const text = await response.text();
  let payload: unknown = text;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      /* keep the raw text for the error message */
    }
  }

  if (!response.ok) {
    const { message, fields } = readErrorBody(payload);
    throw new ApiError(response.status, message, fields);
  }

  return payload as T;
}

/**
 * Fetch a file from the API and hand it to the browser as a download.
 * The token has to travel in a header, so a plain link cannot be used.
 */
export async function downloadFile(path: string, fallbackName: string) {
  const token = getToken();

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      headers: token ? { Authorization: `Token ${token}` } : {},
    });
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Is the backend running?');
  }

  if (!response.ok) {
    let payload: unknown = await response.text();
    try {
      payload = JSON.parse(payload as string);
    } catch {
      /* keep the raw text */
    }
    const { message, fields } = readErrorBody(payload);
    throw new ApiError(response.status, message, fields);
  }

  // Prefer the filename the server chose in Content-Disposition.
  const disposition = response.headers.get('Content-Disposition') ?? '';
  const match = disposition.match(/filename="?([^";]+)"?/);
  const filename = match?.[1] ?? fallbackName;

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body?: unknown) => request<T>(path, { method: 'POST', body: body ?? {} }),
  put: <T>(path: string, body: unknown) => request<T>(path, { method: 'PUT', body }),
  patch: <T>(path: string, body: unknown) => request<T>(path, { method: 'PATCH', body }),
  delete: <T>(path: string, body?: unknown) => request<T>(path, { method: 'DELETE', body: body ?? {} }),
  upload: <T>(path: string, formData: FormData) => request<T>(path, { method: 'POST', formData }),
};
