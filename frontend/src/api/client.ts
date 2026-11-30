/** Thin typed wrapper around the ProofLab REST API. */

import type {
  AlgorithmDetail,
  AlgorithmSummary,
  AttemptDetail,
  AttemptSummary,
  AutoProofResult,
  ProofResult,
  Run,
  User,
} from './types.ts'

const DEFAULT_HOST = typeof window === 'undefined' ? 'localhost' : window.location.hostname
const API_BASE =
  import.meta.env.VITE_API_URL ?? `http://${DEFAULT_HOST}:8000/api/v1`

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

type ValidationIssue = { msg?: string }

function extractDetail(body: unknown): string | null {
  if (body === null || typeof body !== 'object' || !('detail' in body)) {
    return null
  }
  const detail = (body as { detail: unknown }).detail
  if (typeof detail === 'string') {
    return detail
  }
  if (Array.isArray(detail)) {
    const issues = detail as ValidationIssue[]
    const messages = issues
      .map((issue) => issue.msg)
      .filter((message): message is string => Boolean(message))
    return messages.length > 0 ? messages.join('; ') : null
  }
  return null
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: 'include',
  })

  if (response.status === 204) {
    return undefined as T
  }

  const text = await response.text()
  let body: unknown = null
  if (text) {
    try {
      body = JSON.parse(text)
    } catch {
      body = null
    }
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      extractDetail(body) ?? `Ошибка запроса к серверу (${response.status}).`,
    )
  }

  return body as T
}

export const authApi = {
  me: () => request<User>('/auth/me'),
  login: (email: string, password: string) =>
    request<User>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  register: (email: string, displayName: string, password: string) =>
    request<User>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, display_name: displayName, password }),
    }),
  logout: () => request<void>('/auth/logout', { method: 'POST' }),
}

export const algorithmApi = {
  list: () => request<AlgorithmSummary[]>('/algorithms'),
  detail: (slug: string) => request<AlgorithmDetail>(`/algorithms/${slug}`),
  verify: (slug: string, proofCode: string, attemptId: number | null) =>
    request<ProofResult>(`/algorithms/${slug}/verify`, {
      method: 'POST',
      body: JSON.stringify({
        proof_code: proofCode,
        ...(attemptId === null ? {} : { attempt_id: attemptId }),
      }),
    }),
  autoProve: (slug: string) =>
    request<AutoProofResult>(`/algorithms/${slug}/auto-prove`, { method: 'POST' }),
}

export const attemptApi = {
  list: () => request<AttemptSummary[]>('/attempts'),
  detail: (attemptId: number) => request<AttemptDetail>(`/attempts/${attemptId}`),
  create: (algorithmSlug: string, title: string, proofCode: string) =>
    request<AttemptDetail>('/attempts', {
      method: 'POST',
      body: JSON.stringify({
        algorithm_slug: algorithmSlug,
        title,
        proof_code: proofCode,
      }),
    }),
  update: (attemptId: number, title: string, proofCode: string) =>
    request<AttemptDetail>(`/attempts/${attemptId}`, {
      method: 'PATCH',
      body: JSON.stringify({ title, proof_code: proofCode }),
    }),
  remove: (attemptId: number) =>
    request<void>(`/attempts/${attemptId}`, { method: 'DELETE' }),
  runs: (attemptId: number) => request<Run[]>(`/attempts/${attemptId}/runs`),
}

export const runApi = {
  list: () => request<Run[]>('/runs'),
}
