import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { fetchComfyCatalog, fetchSettings, testComfy, updateSettings, type ComfyCatalog } from '../api/settings'
import { M6_ALIGN } from '../align-m6'

void M6_ALIGN

const ONB_KEY = 'xfai_onboarding_done'

export function markOnboardingDone(mode: 'done' | 'skipped' = 'done') {
  localStorage.setItem(ONB_KEY, mode)
}

export function isOnboardingPending(): boolean {
  return !localStorage.getItem(ONB_KEY)
}

/**
 * 首次引导 · mock 06-onboarding.html
 * 可跳过；未测通时生成仍禁用（Studio 已有门禁）。
 */
export function OnboardingPage() {
  const navigate = useNavigate()
  const [step, setStep] = useState<1 | 2 | 3>(1)
  const [baseUrl, setBaseUrl] = useState('http://127.0.0.1:8000')
  const [testing, setTesting] = useState(false)
  const [testOk, setTestOk] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)
  const [workflowId, setWorkflowId] = useState('txt2img_v1')
  const [catalog, setCatalog] = useState<ComfyCatalog | null>(null)

  useEffect(() => {
    void fetchComfyCatalog()
      .then(setCatalog)
      .catch(() => setCatalog(null))
  }, [])

  useEffect(() => {
    void fetchSettings()
      .then((s) => {
        setBaseUrl(s.comfy_base_url || 'http://127.0.0.1:8000')
        setTestOk(s.comfy_last_test_ok === true)
        if (s.comfy_last_test_ok) setStep(3)
        else if (s.comfy_base_url) setStep(2)
        setWorkflowId(s.active_workflow_id || 'txt2img_v1')
      })
      .catch(() => undefined)
  }, [])

  const skip = useCallback(() => {
    markOnboardingDone('skipped')
    navigate('/studio')
  }, [navigate])

  async function onTest() {
    setTesting(true)
    setMsg(null)
    try {
      await updateSettings({ comfy_base_url: baseUrl.trim() })
      const r = await testComfy(baseUrl.trim())
      setTestOk(r.ok)
      setMsg(r.ok ? r.detail ?? '测通成功' : r.message ?? '测通失败')
      if (r.ok) setStep(3)
    } finally {
      setTesting(false)
    }
  }

  async function enterStudio() {
    if (!testOk) return
    await updateSettings({ active_workflow_id: workflowId })
    markOnboardingDone('done')
    navigate('/studio')
  }

  return (
    <AppShell connectionOk={testOk} connectionLabel={testOk ? '本机已连接' : 'Comfy 未测通'} showSearch={false}>
      <div className="page" style={{ maxWidth: 640, margin: '24px auto' }}>
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 8 }}>
          <button type="button" className="btn btn-ghost" onClick={skip}>
            跳过
          </button>
        </div>
        <p
          style={{
            fontSize: 12,
            letterSpacing: '0.08em',
            textTransform: 'uppercase',
            color: 'var(--text-faint)',
            fontFamily: 'var(--font-ui)',
          }}
        >
          Setup · 3 steps
        </p>
        <h1 className="page-title">首次接入本机引擎</h1>
        <p className="page-desc">三步同页展示 · 可跳过但生成将禁用直至测通</p>
        <div className="onb-steps" aria-hidden>
          <span className={step >= 1 ? 'on' : ''} />
          <span className={step >= 2 ? 'on' : ''} />
          <span className={step >= 3 ? 'on' : ''} />
        </div>
        <div className="onb-panels">
          <div className={`panel ${step === 1 ? 'active' : ''}`}>
            <strong style={{ fontFamily: 'var(--font-ui)' }}>1 · 启动 ComfyUI</strong>
            <p style={{ margin: '8px 0 0', fontSize: 13, color: 'var(--text-muted)' }}>
              自备安装并启动。本应用不强制打包引擎。Desktop 常见端口 8000。
            </p>
            {step > 1 ? (
              <span className="pill pill-ok">已完成</span>
            ) : (
              <button type="button" className="btn btn-primary" style={{ marginTop: 12 }} onClick={() => setStep(2)}>
                下一步
              </button>
            )}
          </div>
          <div className={`panel ${step === 2 ? 'active' : ''}`}>
            <strong style={{ fontFamily: 'var(--font-ui)' }}>2 · 填写并测通 URL</strong>
            <div className="field" style={{ marginTop: 12 }}>
              <label htmlFor="onb-url">Base URL</label>
              <input
                id="onb-url"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                disabled={testing}
              />
            </div>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button type="button" className="btn btn-primary" disabled={testing} onClick={() => void onTest()}>
                {testing ? '测通中…' : '测通'}
              </button>
              <button type="button" className="btn btn-secondary" onClick={() => setStep(1)}>
                上一步
              </button>
              <Link className="btn btn-ghost" to="/settings">
                打开完整设置
              </Link>
            </div>
            {msg && <p className={testOk ? 'page-desc' : 'form-error'}>{msg}</p>}
          </div>
          <div className={`panel ${step === 3 ? 'active' : ''}`}>
            <strong style={{ fontFamily: 'var(--font-ui)' }}>3 · 选择钉扎工作流包</strong>
            <p style={{ margin: '8px 0 12px', fontSize: 13, color: 'var(--text-muted)' }}>
              测通成功后可选钉扎包。当前 Wave1 默认 txt2img_v1。
            </p>
            <div className="field">
              <label htmlFor="onb-wf">工作流</label>
              <select
                id="onb-wf"
                value={workflowId}
                onChange={(e) => setWorkflowId(e.target.value)}
                disabled={!testOk}
              >
                {(catalog?.workflows.length
                  ? catalog.workflows.filter((w) => w.kind === 'txt2img')
                  : [
                      { id: 'txt2img_v1', label: 'SD1.5 · 概念原画' },
                      { id: 'txt2img_poster_v1', label: 'SD1.5 · 海报底图' },
                      { id: 'z_image_turbo_v1', label: 'Z-Image Turbo · 快速出图' },
                    ]
                ).map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.label ?? w.id}
                  </option>
                ))}
              </select>
            </div>
            <button
              type="button"
              className="btn btn-primary"
              disabled={!testOk}
              onClick={() => void enterStudio()}
            >
              {testOk ? '进入创作' : '进入创作（待测通）'}
            </button>
          </div>
        </div>
      </div>
    </AppShell>
  )
}
