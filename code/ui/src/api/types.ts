/** Shared API envelope types (D-API). */

export type ApiErrorBody = {
  code: string
  message: string
  job_id?: string
}

export type ApiOk<T> = {
  ok: true
} & T

export type ApiFail = {
  ok: false
  error: ApiErrorBody
}

export type ApiResult<T extends object = Record<string, never>> =
  | ApiOk<T>
  | ApiFail

export type HealthPayload = {
  ok: true
  service: string
  version: string
  data_root?: string
  overall_ok?: boolean
  checked_at?: string
}
