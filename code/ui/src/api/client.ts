/**
 * Unique HTTP entry to orchestrator (:8101).
 * Tauri invoke must not duplicate business logic (D-API).
 */

import { ApiClientError, isApiFail, toApiError } from './errors'
import type { HealthPayload } from './types'

export const ORCH_BASE_URL =
  import.meta.env.VITE_ORCH_BASE_URL ?? 'http://127.0.0.1:8101/api/v1'

export async function request<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const url = `${ORCH_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
  let res: Response
  try {
    res = await fetch(url, {
      ...init,
      headers: {
        Accept: 'application/json',
        ...(init?.headers ?? {}),
      },
    })
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err)
    throw new ApiClientError({
      code: 'ORCH_UNREACHABLE',
      message: `无法连接编排服务：${msg}`,
    })
  }

  let body: unknown = null
  const text = await res.text()
  if (text) {
    try {
      body = JSON.parse(text) as unknown
    } catch {
      throw new ApiClientError({
        code: 'BAD_JSON',
        message: '编排服务返回了非 JSON 响应',
      })
    }
  }

  if (!res.ok) {
    throw toApiError(res.status, body)
  }

  if (isApiFail(body)) {
    throw new ApiClientError(body.error)
  }

  return body as T
}

/** GET /health — M0 smoke. */
export async function fetchHealth(): Promise<HealthPayload> {
  return request<HealthPayload>('/health')
}
