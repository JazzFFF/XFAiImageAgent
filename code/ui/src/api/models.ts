import { request, ORCH_BASE_URL } from './client'

export type RecommendedModel = {
  id: string
  label: string
  folder: string
  filename_hint: string
  modelscope_id?: string | null
  download_url?: string | null
  size_hint?: string
  purpose: string
  required_for: string[]
  manual_hint?: string
  installed: boolean
  match?: string | null
  hint_path: string
  count_in_folder?: number
}

export type ModelsInventory = {
  ok: true
  comfy_ok: boolean
  comfy_detail: string
  comfy_models_root: string
  folders: Record<string, string[]>
  recommended: RecommendedModel[]
  gaps: {
    missing_count: number
    missing_ids: string[]
    pose_ready: boolean
    has_any_checkpoint: boolean
  }
  note?: string
}

export async function fetchLoraList() {
  return request<{ ok: true; items: string[]; count?: number; detail?: string }>('/models/loras')
}

export async function fetchControlnets(hint?: string) {
  const q = hint ? `?hint=${encodeURIComponent(hint)}` : ''
  return request<{ ok: true; items: string[]; count?: number; detail?: string; hint?: string | null }>(
    `/models/controlnets${q}`,
  )
}

export async function fetchIpadapters() {
  return request<{ ok: true; items: string[]; count?: number; detail?: string }>('/models/ipadapters')
}

export async function fetchClipVisions() {
  return request<{ ok: true; items: string[]; count?: number; detail?: string }>(
    '/models/clip-visions',
  )
}

export type LoraEntry = string

export async function fetchModelsInventory() {
  return request<ModelsInventory>('/models/inventory')
}

export async function startModelDownload(recommendedId: string) {
  return request<{ ok: true; job_id: string; job: Record<string, unknown> }>(
    '/models/download',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ recommended_id: recommendedId }),
    },
  )
}

export async function importModelsZip(file: File) {
  const fd = new FormData()
  fd.append('file', file, file.name)
  return request<{ ok: true; count: number; detail: string; copied: string[] }>(
    '/models/import',
    { method: 'POST', body: fd },
  )
}

export async function importModelsDir(sourceDir: string) {
  return request<{ ok: true; count: number; detail: string }>('/models/import-dir', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source_dir: sourceDir }),
  })
}

/** Deep link helper for settings model section */
export function settingsModelsHash() {
  return '/settings#models'
}

void ORCH_BASE_URL
