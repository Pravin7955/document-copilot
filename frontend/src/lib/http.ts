import { env } from '@/lib/env'
import { getAccessToken } from '@/lib/supabase'

const REQUEST_TIMEOUT_MS = 30_000

export class ApiError extends Error {
  readonly status: number | null
  readonly isNetworkError: boolean
  readonly details?: unknown

  constructor(
    message: string,
    status: number | null,
    isNetworkError: boolean,
    details?: unknown,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.isNetworkError = isNetworkError
    this.details = details
  }
}

type RequestOptions = Omit<RequestInit, 'body' | 'headers' | 'signal'> & {
  body?: unknown
  headers?: HeadersInit
  signal?: AbortSignal
  timeoutMs?: number
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers: requestHeaders, signal, timeoutMs = REQUEST_TIMEOUT_MS, ...init } = options
  const headers = new Headers(requestHeaders)
  headers.set('Accept', 'application/json')

  if (body !== undefined) headers.set('Content-Type', 'application/json')

  try {
    const token = await getAccessToken()
    if (token) headers.set('Authorization', `Bearer ${token}`)

    const timeoutSignal = AbortSignal.timeout(timeoutMs)
    const combinedSignal = signal ? AbortSignal.any([signal, timeoutSignal]) : timeoutSignal
    const response = await fetch(`${env.apiBaseUrl}${path.startsWith('/') ? path : `/${path}`}`, {
      ...init,
      headers,
      signal: combinedSignal,
      body: body === undefined ? undefined : JSON.stringify(body),
    })

    const text = await response.text()
    const payload: unknown = text ? parseResponse(text) : undefined
    if (!response.ok) {
      throw new ApiError(errorMessage(payload, response.statusText || 'Request failed'), response.status, false, payload)
    }

    return payload as T
  } catch (error) {
    if (error instanceof ApiError) throw error
    throw new ApiError(
      error instanceof Error && error.name === 'TimeoutError'
        ? 'The request timed out.'
        : error instanceof Error && error.name === 'AbortError'
          ? 'The request was cancelled.'
          : error instanceof Error
            ? error.message
            : 'A network error occurred.',
      null,
      true,
      error,
    )
  }
}

function parseResponse(text: string): unknown {
  try {
    return JSON.parse(text) as unknown
  } catch {
    return text
  }
}

function errorMessage(payload: unknown, fallback: string): string {
  if (typeof payload === 'object' && payload !== null && 'detail' in payload) {
    const detail = payload.detail
    if (typeof detail === 'string') return detail
  }
  return fallback
}

export const http = {
  get: <T>(path: string, options?: RequestOptions) => request<T>(path, { ...options, method: 'GET' }),
  post: <T>(path: string, body?: unknown, options?: RequestOptions) => request<T>(path, { ...options, method: 'POST', body }),
  put: <T>(path: string, body?: unknown, options?: RequestOptions) => request<T>(path, { ...options, method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown, options?: RequestOptions) => request<T>(path, { ...options, method: 'PATCH', body }),
  delete: <T>(path: string, options?: RequestOptions) => request<T>(path, { ...options, method: 'DELETE' }),
}
