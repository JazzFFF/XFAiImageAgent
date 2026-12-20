import type { ApiErrorBody, ApiFail } from './types'

export class ApiClientError extends Error {
  readonly code: string
  readonly jobId?: string

  constructor(body: ApiErrorBody) {
    super(body.message)
    this.name = 'ApiClientError'
    this.code = body.code
    this.jobId = body.job_id
  }
}

export function isApiFail(value: unknown): value is ApiFail {
  if (!value || typeof value !== 'object') return false
  const v = value as Record<string, unknown>
  return v.ok === false && typeof v.error === 'object' && v.error !== null
}

export function toApiError(status: number, body: unknown): ApiClientError {
  if (isApiFail(body)) {
    return new ApiClientError(body.error)
  }
  return new ApiClientError({
    code: 'HTTP_ERROR',
    message: `请求失败（HTTP ${status}）`,
  })
}
