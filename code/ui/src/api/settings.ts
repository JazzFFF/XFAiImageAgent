import { request } from './client'

export type CmykProfileOption = {
  id: string
  label: string
  region: string
  hint: string
  available: boolean
  icc_file: string
  output_condition: string
}

export type PublicSettings = {
  comfy_base_url: string
  library_root: string
  library_root_effective?: string
  prompt_expand_enabled: boolean
  llm_api_key_masked?: string
  theme: string
  comfy_last_test_ok: boolean | null
  comfy_last_test_at: string | null
  comfy_last_test_detail: string
  active_workflow_id: string
  default_checkpoint?: string
  prepress_cmyk_profile?: string
  prepress_cmyk_custom_path?: string
  prepress_cmyk_profiles?: CmykProfileOption[]
  prompt_input_mode?: 'both' | 'free' | 'wizard'
  last_session_id?: string
  comfy_models_root?: string
  modelscope_endpoint?: string
  active_workflow?: {
    id: string
    hash?: string
    path?: string
    error?: string
  }
}

export async function fetchSettings(): Promise<PublicSettings> {
  const res = await request<{ ok: true; settings: PublicSettings }>('/settings')
  return res.settings
}

export async function updateSettings(
  patch: Partial<{
    comfy_base_url: string
    library_root: string
    prompt_expand_enabled: boolean
    llm_api_key: string
    theme: string
    active_workflow_id: string
    default_checkpoint: string
    prepress_cmyk_profile: string
    prepress_cmyk_custom_path: string
    prompt_input_mode: 'both' | 'free' | 'wizard'
    last_session_id: string
    comfy_models_root: string
    modelscope_endpoint: string
  }>,
): Promise<PublicSettings> {
  const res = await request<{ ok: true; settings: PublicSettings }>('/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(patch),
  })
  return res.settings
}

export async function testComfy(baseUrl?: string): Promise<{
  ok: boolean
  detail?: string
  tested_at?: string
  code?: string
  message?: string
}> {
  try {
    const res = await request<{ ok: true; detail: string; tested_at: string }>(
      '/settings/comfy/test',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(baseUrl ? { base_url: baseUrl } : {}),
      },
    )
    return { ok: true, detail: res.detail, tested_at: res.tested_at }
  } catch (err) {
    const e = err as { code?: string; message?: string }
    return {
      ok: false,
      code: e.code,
      message: e.message,
      detail: e.message,
    }
  }
}

export type WorkflowPin = {
  id: string
  kind: string
  engine: string
  label: string
  hash: string
  defaults?: Record<string, unknown>
}

export type ComfyCatalog = {
  workflows: WorkflowPin[]
  models: {
    checkpoints: string[]
    diffusion_models: string[]
    text_encoders: string[]
    vae: string[]
  }
}

export async function fetchComfyCatalog(): Promise<ComfyCatalog> {
  const res = await request<{ ok: true; workflows: WorkflowPin[]; models: ComfyCatalog['models'] }>(
    '/settings/comfy/catalog',
  )
  return { workflows: res.workflows, models: res.models }
}

