import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  composePrompt,
  fetchPromptWizardSchema,
  type PromptWizardSchema,
  type WizardForm,
} from '../../api/chat'

type ApplyPayload = {
  prompt: string
  negative: string
  summary: string
  steps?: number
  wizard: WizardForm
}

type Props = {
  scene: string
  disabled?: boolean
  /** 历史回填：变更 restoreKey 时应用 initialForm */
  initialForm?: Partial<WizardForm> | null
  restoreKey?: number
  onApply: (payload: ApplyPayload) => void
  onApplyAndGenerate: (payload: ApplyPayload) => void
  onFormChange?: (form: WizardForm) => void
}

const EMPTY: WizardForm = {
  subject: '',
  style: '写实摄影',
  composition: '近景特写',
  lighting: '自然光',
  color_mood: '暖色',
  purpose: '通用',
  extra: '',
}

export function PromptWizard({
  scene,
  disabled,
  initialForm,
  restoreKey = 0,
  onApply,
  onApplyAndGenerate,
  onFormChange,
}: Props) {
  const [step, setStep] = useState(1)
  const [schema, setSchema] = useState<PromptWizardSchema | null>(null)
  const [form, setForm] = useState<WizardForm>(EMPTY)
  const [preview, setPreview] = useState<{
    prompt: string
    negative: string
    summary: string
    subject_en?: string
    steps?: number
  } | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    void fetchPromptWizardSchema()
      .then((s) => {
        setSchema(s)
        setForm((f) => ({
          ...f,
          style: f.style || s.defaults.style,
          composition: f.composition || s.defaults.composition,
          lighting: f.lighting || s.defaults.lighting,
          color_mood: f.color_mood || s.defaults.color_mood,
          purpose: f.purpose || s.defaults.purpose,
        }))
      })
      .catch(() => setSchema(null))
  }, [])

  useEffect(() => {
    if (!restoreKey || !initialForm) return
    setForm((prev) => ({ ...EMPTY, ...prev, ...initialForm }))
    setPreview(null)
    setStep(1)
    setError(null)
  }, [restoreKey, initialForm])

  const steps = schema?.steps ?? [
    { id: 'subject', title: '画什么', required: true },
    { id: 'style_purpose', title: '风格与用途' },
    { id: 'composition_light', title: '构图与光线' },
    { id: 'color_extra', title: '色彩与补充' },
    { id: 'preview', title: '预览确认' },
  ]

  const patch = useCallback(
    (p: Partial<WizardForm>) => {
      setForm((prev) => {
        const next = { ...prev, ...p }
        onFormChange?.(next)
        return next
      })
      setPreview(null)
    },
    [onFormChange],
  )

  const canNext = useMemo(() => {
    if (step === 1) return form.subject.trim().length > 0
    return true
  }, [step, form.subject])

  async function buildPreview() {
    setError(null)
    setBusy(true)
    try {
      const res = await composePrompt({ ...form, scene })
      setPreview({
        prompt: res.prompt,
        negative: res.negative,
        summary: res.user_summary,
        subject_en: res.subject_en,
        steps: res.suggested_steps,
      })
      if (res.suggested_composition && res.suggested_composition !== form.composition) {
        setForm((f) => ({ ...f, composition: res.suggested_composition || f.composition }))
      }
      setStep(5)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  function emitApply(mode: 'apply' | 'generate') {
    if (!preview) return
    const payload: ApplyPayload = {
      prompt: preview.prompt,
      negative: preview.negative,
      summary: preview.summary,
      steps: preview.steps,
      wizard: { ...form },
    }
    if (mode === 'apply') onApply(payload)
    else onApplyAndGenerate(payload)
  }

  return (
    <div className="prompt-wizard">
      <div className="wizard-h" style={{ marginBottom: 12 }}>
        {steps.map((s, i) => (
          <button
            key={s.id}
            type="button"
            className={step === i + 1 ? 'on' : ''}
            disabled={disabled}
            onClick={() => setStep(i + 1)}
          >
            {i + 1} {s.title}
          </button>
        ))}
      </div>

      {error && <p style={{ color: 'var(--danger)', fontSize: 13, margin: '0 0 8px' }}>{error}</p>}

      {step === 1 && (
        <div className="field">
          <label>画什么？（必填，中文即可）</label>
          <textarea
            rows={3}
            placeholder="例如：一只红苹果放在木桌上 / 赛博朋克雨夜街道"
            value={form.subject}
            disabled={disabled}
            onChange={(e) => patch({ subject: e.target.value })}
          />
          <span style={{ fontSize: 12, color: 'var(--text-faint)' }}>
            中文即可 · 系统会自动译成英文主体并补场景词（如游泳→swimming pool）
          </span>
        </div>
      )}

      {step === 2 && schema && (
        <>
          <div className="field">
            <label>风格</label>
            <select value={form.style} disabled={disabled} onChange={(e) => patch({ style: e.target.value })}>
              {schema.fields.style.map((o) => (
                <option key={o} value={o}>
                  {o}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>用途</label>
            <select
              value={form.purpose}
              disabled={disabled}
              onChange={(e) => patch({ purpose: e.target.value })}
            >
              {schema.fields.purpose.map((o) => (
                <option key={o} value={o}>
                  {o}
                </option>
              ))}
            </select>
          </div>
        </>
      )}

      {step === 3 && schema && (
        <>
          <div className="field">
            <label>构图</label>
            <select
              value={form.composition}
              disabled={disabled}
              onChange={(e) => patch({ composition: e.target.value })}
            >
              {schema.fields.composition.map((o) => (
                <option key={o} value={o}>
                  {o}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>光线</label>
            <select
              value={form.lighting}
              disabled={disabled}
              onChange={(e) => patch({ lighting: e.target.value })}
            >
              {schema.fields.lighting.map((o) => (
                <option key={o} value={o}>
                  {o}
                </option>
              ))}
            </select>
          </div>
        </>
      )}

      {step === 4 && schema && (
        <>
          <div className="field">
            <label>色彩氛围</label>
            <select
              value={form.color_mood}
              disabled={disabled}
              onChange={(e) => patch({ color_mood: e.target.value })}
            >
              {schema.fields.color_mood.map((o) => (
                <option key={o} value={o}>
                  {o}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>补充说明（可选）</label>
            <input
              value={form.extra}
              disabled={disabled}
              placeholder="例如：不要文字、要留白"
              onChange={(e) => patch({ extra: e.target.value })}
            />
          </div>
        </>
      )}

      {step === 5 && preview && (
        <div className="panel" style={{ padding: 12, marginBottom: 8 }}>
          <p style={{ margin: '0 0 6px', fontSize: 12, color: 'var(--text-muted)' }}>中文摘要</p>
          <p style={{ margin: '0 0 12px' }}>{preview.summary}</p>
          {preview.subject_en && (
            <>
              <p style={{ margin: '0 0 6px', fontSize: 12, color: 'var(--text-muted)' }}>主体英译</p>
              <p style={{ margin: '0 0 12px', fontSize: 13 }}>{preview.subject_en}</p>
            </>
          )}
          <p style={{ margin: '0 0 6px', fontSize: 12, color: 'var(--text-muted)' }}>合成 prompt</p>
          <pre className="readme" style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
            {preview.prompt}
          </pre>
          <p style={{ margin: '12px 0 6px', fontSize: 12, color: 'var(--text-muted)' }}>negative</p>
          <pre className="readme" style={{ margin: 0, whiteSpace: 'pre-wrap', fontSize: 11 }}>
            {preview.negative}
          </pre>
        </div>
      )}

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 8 }}>
        {step > 1 && (
          <button type="button" className="btn btn-secondary" disabled={disabled || busy} onClick={() => setStep(step - 1)}>
            上一步
          </button>
        )}
        {step < 4 && (
          <button
            type="button"
            className="btn btn-primary"
            disabled={disabled || !canNext}
            onClick={() => setStep(step + 1)}
          >
            下一步
          </button>
        )}
        {step === 4 && (
          <button type="button" className="btn btn-primary" disabled={disabled || busy || !canNext} onClick={() => void buildPreview()}>
            {busy ? '合成中…' : '预览合成'}
          </button>
        )}
        {step === 5 && preview && (
          <>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={disabled}
              onClick={() => emitApply('apply')}
            >
              填入输入框
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={disabled}
              onClick={() => emitApply('generate')}
            >
              填入并生成
            </button>
            <button type="button" className="btn btn-ghost" disabled={disabled || busy} onClick={() => void buildPreview()}>
              重新合成
            </button>
          </>
        )}
      </div>
    </div>
  )
}
