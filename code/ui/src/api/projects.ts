/** M6 API: health + env-export + projects. */

import { request } from './client'
import type { HealthPayload } from './types'

export type HealthCheck = {
  id: string
  label: string
  ok: boolean
  status: 'ok' | 'warn' | 'fail' | string
  detail: string
  base_url?: string
  path?: string
  free_gb?: number
  gpu?: HealthCheck
}

export type HealthReport = HealthPayload & {
  overall_ok?: boolean
  checked_at?: string
  checks?: HealthCheck[]
  data_root?: string
  comfy_configured?: boolean
  comfy_last_test_ok?: boolean | null
  jobs_running?: number
}

export async function fetchHealthReport(): Promise<HealthReport> {
  return request<HealthReport>('/health')
}

export async function exportEnvInventory(): Promise<{
  ok: true
  path: string
  checked_at?: string
  overall_ok?: boolean
}> {
  return request('/priv/env-export', { method: 'POST' })
}

export type ProjectItem = {
  id: string
  name: string
  root_path: string
  created_at: string
  updated_at?: string
  version_count?: number
  status?: string
  cover_asset_id?: string | null
}

export type ProjectListOpts = {
  q?: string
  page?: number
  page_size?: number
  sort?: 'name' | 'updated_at'
  order?: 'asc' | 'desc'
  updated_within?: 'today' | '7d' | 'all'
  status?: 'all' | 'ready' | 'empty'
}

export async function listProjects(opts?: ProjectListOpts) {
  const sp = new URLSearchParams()
  if (opts?.q) sp.set('q', opts.q)
  if (opts?.page) sp.set('page', String(opts.page))
  if (opts?.page_size) sp.set('page_size', String(opts.page_size))
  if (opts?.sort) sp.set('sort', opts.sort)
  if (opts?.order) sp.set('order', opts.order)
  if (opts?.updated_within && opts.updated_within !== 'all') {
    sp.set('updated_within', opts.updated_within)
  }
  if (opts?.status && opts.status !== 'all') {
    sp.set('status', opts.status)
  }
  const qs = sp.toString()
  return request<{
    ok: true
    items: ProjectItem[]
    total: number
    page: number
    page_size: number
  }>(`/projects${qs ? `?${qs}` : ''}`)
}

export async function createProject(name: string) {
  return request<{
    ok: true
    project: ProjectItem
  }>('/projects', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  })
}

export async function deleteProject(id: string) {
  return request<{ ok: true; deleted: string }>(`/projects/${id}`, {
    method: 'DELETE',
  })
}

const ACTIVE_KEY = 'xfai_active_project_id'

export function getActiveProjectId(): string | null {
  return localStorage.getItem(ACTIVE_KEY)
}

export function setActiveProjectId(id: string) {
  localStorage.setItem(ACTIVE_KEY, id)
  sessionStorage.removeItem('xfai_session_id')
}

export async function ensureDefaultProject(): Promise<string> {
  const listed = await listProjects({ page_size: 100 })
  const active = getActiveProjectId()
  if (active && listed.items.some((p) => p.id === active)) {
    return active
  }
  if (listed.items.length > 0) {
    const id = listed.items[0].id
    setActiveProjectId(id)
    return id
  }
  const created = await createProject('默认项目')
  setActiveProjectId(created.project.id)
  return created.project.id
}
