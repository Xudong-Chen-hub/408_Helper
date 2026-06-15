/**
 * Lightweight fetch wrapper for backend API calls.
 * Uses native fetch — no extra dependencies.
 */

const BASE_URL = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

interface ApiError {
  status: number
  detail: string
}

export class ApiException extends Error {
  status: number
  constructor(err: ApiError) {
    super(err.detail)
    this.status = err.status
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const opts: RequestInit = {
    method,
    headers: { 'Content-Type': 'application/json' },
  }

  const token = localStorage.getItem('auth-token')
  if (token) {
    ;(opts.headers as Record<string, string>)['Authorization'] = `Bearer ${token}`
  }

  if (body && method !== 'GET') {
    opts.body = JSON.stringify(body)
  }

  const res = await fetch(`${BASE_URL}${path}`, opts)

  if (!res.ok) {
    const detail = await res.json().then(d => d.detail).catch(() => res.statusText)
    throw new ApiException({ status: res.status, detail: detail || 'Unknown error' })
  }

  return res.json()
}

export const api = {
  get:    <T>(path: string)                    => request<T>('GET', path),
  post:   <T>(path: string, body?: unknown)    => request<T>('POST', path, body),
  delete: <T>(path: string)                    => request<T>('DELETE', path),
}

// File upload helper (multipart, not JSON)
export async function uploadFile<T>(path: string, file: File): Promise<T> {
  const form = new FormData()
  form.append('file', file)

  const token = localStorage.getItem('auth-token')
  const headers: Record<string, string> = {}
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers,
    body: form,
  })

  if (!res.ok) {
    const detail = await res.json().then(d => d.detail).catch(() => res.statusText)
    throw new ApiException({ status: res.status, detail: detail || 'Upload failed' })
  }

  return res.json()
}
