import { request } from './client'

export type PromptWizardSchema = {
  steps: { id: string; title: string; required?: boolean }[]
  fields: {
    style: string[]
    composition: string[]
    lighting: string[]
    color_mood: string[]
    purpose: string[]
  }
  defaults: {
    style: string
    composition: string
    lighting: string
    color_mood: string
    purpose: string
  }
}

export type WizardForm = {
  subject: string
  style: string
  composition: string
  lighting: string
  color_mood: string
  purpose: string
  extra: string
}

export type ComposeResult = {
  ok: true
  prompt: string
  negative: string
  breakdown: Record<string, string>
  user_summary: string
  subject_en?: string
  subject_translated?: boolean
  suggested_steps?: number
  suggested_composition?: string
}

export async function fetchPromptWizardSchema() {
  return request<{ ok: true } & PromptWizardSchema>('/chat/prompt-wizard/schema')
}

export async function composePrompt(body: WizardForm & { scene?: string }) {
  return request<ComposeResult>('/chat/prompt-wizard/compose', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}
