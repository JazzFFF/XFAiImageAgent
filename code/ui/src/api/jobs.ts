import { ORCH_BASE_URL, request } from './client'
import type { CmykProfileOption } from './settings'

export type Job = {
  id: string
  type: string
  status: string
  seed: number | null
  workflow_id: string
  workflow_hash: string
  params: Record<string, unknown>
  progress: { phase?: string; percent?: number; detail?: string; prompt_id?: string }
  error_code: string | null
  created_at: string
  finished_at: string | null
}

export type Asset = {
  id: string
  job_id: string
  session_id: string | null
  path: string
  w: number | null
  h: number | null
  sha256: string
  created_at: string
}

export type VersionItem = {
  index: number
  label: string
  asset: Asset
  job_type: string
  job_status: string
  seed: number | null
  workflow_id: string | null
  prompt: string | null
  is_current: boolean
  can_set_current: boolean
}

export type SessionSummary = {
  id: string
  project_id: string
  created_at: string
  current_asset_id: string | null
  cover: Asset | null
  asset_count: number
  failed_count: number
}

export type TuneParams = {
  steps?: number
  cfg?: number
  sampler_name?: string
  scheduler?: string
  width?: number
  height?: number
  denoise?: number
  seed?: number | null
}

export type LoraParam = {
  name: string
  strength_model?: number
  strength_clip?: number
}

export type ControlParam = {
  type?: string
  enabled?: boolean
  strength?: number
  controlnet_name?: string | null
  ipadapter_name?: string | null
  clip_vision_name?: string | null
  ref_id?: string | null
  preprocessor?: string
}

export type AttemptItem = {
  kind: 'asset' | 'attempt'
  id: string
  job_id: string | null
  status: string
  job_type: string
  seed: number | null
  workflow_id: string | null
  prompt: string | null
  negative: string | null
  wizard: Record<string, unknown> | null
  tune?: TuneParams | null
  loras?: LoraParam[] | null
  control?: ControlParam | null
  error_code: string | null
  error_detail?: string | null
  created_at: string
  is_current: boolean
  path_missing: boolean
  asset: Asset | null
}

export function assetFileUrl(assetId: string): string {
  return `${ORCH_BASE_URL}/assets/${assetId}/file`
}

export async function createSession(projectId: string) {
  return request<{ ok: true; session: { id: string; project_id: string } }>(
    '/sessions',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ project_id: projectId }),
    },
  )
}

export async function listSessions(projectId?: string, limit = 20) {
  const q = new URLSearchParams()
  if (projectId) q.set('project_id', projectId)
  q.set('limit', String(limit))
  return request<{ ok: true; items: SessionSummary[]; count: number }>(`/sessions?${q}`)
}

export async function getSession(sessionId: string) {
  return request<{
    ok: true
    session: { id: string; project_id: string; created_at: string }
    current_asset_id: string | null
    asset: Asset | null
    attempts: AttemptItem[]
  }>(`/sessions/${sessionId}`)
}

export async function openSession(sessionId: string) {
  return request<{
    ok: true
    session: { id: string; project_id: string; created_at: string }
    current_asset_id: string | null
    asset: Asset | null
  }>(`/sessions/${sessionId}/open`, { method: 'POST' })
}

export async function listAttempts(sessionId: string, limit = 40) {
  return request<{ ok: true; items: AttemptItem[]; count: number }>(
    `/sessions/${sessionId}/attempts?limit=${limit}`,
  )
}

export async function postMessage(sessionId: string, text: string) {
  return request<{ ok: true; message: { id: string; text: string } }>(
    `/sessions/${sessionId}/messages`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, role: 'user' }),
    },
  )
}

export async function listMessages(sessionId: string) {
  return request<{ ok: true; items: Array<{ id: string; role: string; text: string }> }>(
    `/sessions/${sessionId}/messages`,
  )
}

export async function getSessionCurrent(sessionId: string) {
  return request<{ ok: true; current_asset_id: string | null; asset: Asset | null }>(
    `/sessions/${sessionId}/current`,
  )
}

export async function listVersions(sessionId: string) {
  return request<{ ok: true; items: VersionItem[]; count: number }>(
    `/sessions/${sessionId}/versions`,
  )
}

export async function setCurrentAsset(sessionId: string, assetId: string) {
  return request<{ ok: true; current_asset_id: string; asset: Asset }>(
    `/assets/${assetId}/set-current`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: sessionId }),
    },
  )
}

export async function submitTxt2Img(body: {
  session_id: string
  project_id: string
  prompt: string
  negative?: string
  seed?: number
  client_request_id?: string
  width?: number
  height?: number
  steps?: number
  workflow_id?: string
  ckpt_name?: string
  wizard?: Record<string, unknown>
  tune?: TuneParams
  loras?: LoraParam[]
  control?: ControlParam
  ref_id?: string
}) {
  return request<{ ok: true; job_id: string; seed: number }>('/jobs/txt2img', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export async function submitImg2Img(body: {
  session_id: string
  project_id: string
  prompt: string
  negative?: string
  source_asset_id?: string
  denoise?: number
  client_request_id?: string
  wizard?: Record<string, unknown>
  tune?: TuneParams
  loras?: LoraParam[]
  control?: ControlParam
  ref_id?: string
}) {
  return request<{ ok: true; job_id: string; seed: number }>('/jobs/img2img', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export async function submitInpaint(body: {
  session_id: string
  project_id: string
  prompt: string
  mask_id: string
  negative?: string
  source_asset_id?: string
  denoise?: number
  client_request_id?: string
  wizard?: Record<string, unknown>
  tune?: TuneParams
  loras?: LoraParam[]
  control?: ControlParam
  ref_id?: string
}) {
  return request<{ ok: true; job_id: string; seed: number }>('/jobs/inpaint', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export async function uploadMask(projectId: string, sessionId: string, blob: Blob) {
  const fd = new FormData()
  fd.append('project_id', projectId)
  fd.append('session_id', sessionId)
  fd.append('file', blob, 'mask.png')
  return request<{ ok: true; mask_id: string; bytes: number }>('/masks', {
    method: 'POST',
    body: fd,
  })
}

export async function uploadRef(projectId: string, sessionId: string, file: File | Blob, filename = 'ref.png') {
  const fd = new FormData()
  fd.append('project_id', projectId)
  fd.append('session_id', sessionId)
  fd.append('file', file, filename)
  return request<{ ok: true; ref_id: string; bytes: number }>('/refs', {
    method: 'POST',
    body: fd,
  })
}

export async function retrySameSeed(jobId: string) {
  return request<{ ok: true; job_id: string; seed: number }>(
    `/jobs/${jobId}/retry-seed`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' },
  )
}

export async function getJob(jobId: string) {
  return request<{ ok: true; job: Job; asset: Asset | null }>(`/jobs/${jobId}`)
}

export async function cancelJob(jobId: string) {
  return request<{ ok: true; job: Job; note?: string }>(`/jobs/${jobId}/cancel`, {
    method: 'POST',
  })
}

export async function cancelAllActive() {
  return request<{ ok: true; cancelled: string[]; count: number }>('/jobs/cancel-active', {
    method: 'POST',
  })
}

export async function listJobs(limit = 50) {
  return request<{ ok: true; items: Job[] }>(`/jobs?limit=${limit}`)
}

export type ExportRecord = {
  id: string
  asset_id: string | null
  kind: string
  path: string
  path_missing: boolean
  spec: Record<string, unknown>
  created_at: string
}

export async function fetchCmykProfiles(customPath?: string) {
  const q = customPath ? `?custom_path=${encodeURIComponent(customPath)}` : ''
  return request<{
    ok: true
    profiles: CmykProfileOption[]
    active_profile_id: string
  }>(`/exports/cmyk-profiles${q}`)
}

export async function submitExport(body: {
  session_id: string
  project_id: string
  asset_id?: string
  kind: '4k' | 'print'
  template?: string
  width_mm?: number
  height_mm?: number
  dpi?: number
  bleed_mm?: number
  cmyk_profile?: string
  client_request_id?: string
}) {
  return request<{ ok: true; job_id: string; preview_spec: Record<string, unknown> }>(
    '/jobs/export',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    },
  )
}

export async function listExports(projectId?: string) {
  const q = projectId ? `?project_id=${encodeURIComponent(projectId)}` : ''
  return request<{ ok: true; items: ExportRecord[] }>(`/exports${q}`)
}

export async function printPreview(params: {
  template: string
  width_mm?: number
  height_mm?: number
  dpi?: number
  bleed_mm?: number
  cmyk_profile?: string
}) {
  const sp = new URLSearchParams({ template: params.template, dpi: String(params.dpi ?? 300) })
  if (params.bleed_mm != null) sp.set('bleed_mm', String(params.bleed_mm))
  if (params.cmyk_profile) sp.set('cmyk_profile', params.cmyk_profile)
  if (params.width_mm != null) sp.set('width_mm', String(params.width_mm))
  if (params.height_mm != null) sp.set('height_mm', String(params.height_mm))
  return request<{ ok: true; spec: Record<string, number | string> }>(
    `/exports/print-preview?${sp}`,
  )
}

export { ensureDefaultProject } from './projects'
