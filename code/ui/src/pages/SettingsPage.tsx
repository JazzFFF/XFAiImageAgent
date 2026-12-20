import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import {
  fetchComfyCatalog,
  fetchSettings,
  testComfy,
  updateSettings,
  type ComfyCatalog,
  type CmykProfileOption,
  type PublicSettings,
} from '../api/settings'
import { ApiClientError } from '../api/errors'
import { M1_ALIGN } from '../align-m1'
import { ModelCenterPanel } from '../features/models/ModelCenterPanel'

/**
 * 对齐清单 · T-SET-01
 * Mocks: 05-settings.html
 * - 三步向导：连接 / 当前引擎 / 挑选工作流
 * - 库根、测通成功/失败 pill、控件禁用态
 * - 禁止 Ant 默认紫皮
 */
void M1_ALIGN

export function SettingsPage() {
  const [settings, setSettings] = useState<PublicSettings | null>(null)
  const [baseUrl, setBaseUrl] = useState('http://127.0.0.1:8000')
  const [libraryRoot, setLibraryRoot] = useState('')
  const [wizard, setWizard] = useState<1 | 2 | 3>(1)
  const [testing, setTesting] = useState(false)
  const [testMsg, setTestMsg] = useState<string | null>(null)
  const [testOk, setTestOk] = useState<boolean | null>(null)
  const [libError, setLibError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [catalog, setCatalog] = useState<ComfyCatalog | null>(null)
  const [workflowId, setWorkflowId] = useState('txt2img_v1')
  const [checkpoint, setCheckpoint] = useState('')
  const [cmykProfile, setCmykProfile] = useState('iso_coated_v2')
  const [cmykCustomPath, setCmykCustomPath] = useState('')
  const [cmykProfiles, setCmykProfiles] = useState<CmykProfileOption[]>([])
  const [promptInputMode, setPromptInputMode] = useState<'both' | 'free' | 'wizard'>('both')
  const [modelsRoot, setModelsRoot] = useState('')
  const [modelscopeEndpoint, setModelscopeEndpoint] = useState('https://www.modelscope.cn')

  const load = useCallback(async () => {
    const s = await fetchSettings()
    setSettings(s)
    setBaseUrl(s.comfy_base_url || 'http://127.0.0.1:8000')
    setLibraryRoot(s.library_root || s.library_root_effective || '')
    setWorkflowId(s.active_workflow_id || 'txt2img_v1')
    setCheckpoint(s.default_checkpoint || '')
    setCmykProfile(s.prepress_cmyk_profile || 'iso_coated_v2')
    setCmykCustomPath(s.prepress_cmyk_custom_path || '')
    setCmykProfiles(s.prepress_cmyk_profiles || [])
    setPromptInputMode((s.prompt_input_mode as 'both' | 'free' | 'wizard') || 'both')
    setModelsRoot(s.comfy_models_root || '')
    setModelscopeEndpoint(s.modelscope_endpoint || 'https://www.modelscope.cn')
    setTestOk(s.comfy_last_test_ok)
    if (s.comfy_last_test_detail) {
      setTestMsg(
        s.comfy_last_test_ok
          ? `上次成功 ${s.comfy_last_test_at ?? ''}`
          : s.comfy_last_test_detail,
      )
    }
  }, [])

  useEffect(() => {
    void load().catch((e: Error) => setTestMsg(e.message))
  }, [load])

  useEffect(() => {
    if (wizard !== 3) return
    void fetchComfyCatalog()
      .then(setCatalog)
      .catch(() => setCatalog(null))
  }, [wizard])

  const activePin = catalog?.workflows.find((w) => w.id === workflowId)
  const isSd15 = !activePin || activePin.engine === 'sd15'

  async function onSave() {
    setBusy(true)
    setLibError(null)
    try {
      if (!libraryRoot.trim()) {
        setLibError('库根不能为空')
        return
      }
      const s = await updateSettings({
        comfy_base_url: baseUrl.trim(),
        library_root: libraryRoot.trim(),
      })
      setSettings(s)
    } catch (e) {
      if (e instanceof ApiClientError && e.code === 'PATH_PERMISSION') {
        setLibError(e.message)
      } else {
        setTestMsg(e instanceof Error ? e.message : String(e))
      }
    } finally {
      setBusy(false)
    }
  }

  async function onTest() {
    setTesting(true)
    setTestMsg(null)
    try {
      await updateSettings({ comfy_base_url: baseUrl.trim() })
      const r = await testComfy(baseUrl.trim())
      setTestOk(r.ok)
      setTestMsg(r.ok ? r.detail ?? '测通成功' : r.message ?? r.detail ?? '测通失败')
      await load()
    } finally {
      setTesting(false)
    }
  }

  const connOk = testOk === true

  return (
    <AppShell
      connectionOk={connOk}
      connectionLabel={connOk ? '本机已连接' : 'Comfy 未测通'}
      showSearch={false}
      rightExtra={
        <>
          <Link className="btn btn-ghost" to="/health">
            健康检查
          </Link>
          <Link className="btn btn-ghost" to="/about">
            关于
          </Link>
          <Link className="btn btn-ghost" to="/studio">
            ← 回创作
          </Link>
        </>
      }
    >
      <div className="page">
        <h1 className="page-title">引擎与系统设置</h1>
        <p className="page-desc">
          B-Model full：连接 → 当前 → 挑选 · 另含库根 / 主题 / 诊断 · 对齐方案2 mock 05
        </p>

        <div className="wizard-h">
          <button type="button" className={wizard === 1 ? 'on' : ''} onClick={() => setWizard(1)}>
            1 连接
          </button>
          <button type="button" className={wizard === 2 ? 'on' : ''} onClick={() => setWizard(2)}>
            2 当前引擎
          </button>
          <button type="button" className={wizard === 3 ? 'on' : ''} onClick={() => setWizard(3)}>
            3 挑选工作流
          </button>
        </div>

        {wizard === 1 && (
          <section className="step-block" id="step1">
            <div className="step-idx">Step 1 · 连接</div>
            <h2>ComfyUI 与可选本地 LLM</h2>
            <div className="field" style={{ maxWidth: 480, marginTop: 14 }}>
              <label htmlFor="comfy-url">Base URL</label>
              <input
                id="comfy-url"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
              />
              <span style={{ fontSize: 12, color: 'var(--text-faint)' }}>
                默认 loopback · 可改内网 GPU
              </span>
            </div>
            <div className="field" style={{ maxWidth: 480 }}>
              <label htmlFor="llm-key">本地 LLM API Key（扩写，可选）</label>
              <input
                id="llm-key"
                type="password"
                value={settings?.llm_api_key_masked ? '••••••••••••' : ''}
                placeholder="未配置"
                readOnly
              />
              <span style={{ fontSize: 12, color: 'var(--text-faint)' }}>
                掩码显示 · 仅 localhost · Wave1 可后配
              </span>
            </div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
              <button
                type="button"
                className="btn btn-secondary"
                disabled={testing}
                onClick={() => void onTest()}
              >
                {testing ? '测通中…' : '测通'}
              </button>
              {testOk === true && <span className="pill pill-ok">{testMsg}</span>}
              {testOk === false && (
                <span className="pill pill-fail">{testMsg || 'COMFY_DOWN'}</span>
              )}
            </div>
          </section>
        )}

        {wizard === 2 && (
          <section className="step-block" id="step2">
            <div className="step-idx">Step 2 · 当前</div>
            <h2>当前引擎锚点</h2>
            <p style={{ margin: '8px 0 0', color: 'var(--text-muted)', fontSize: 13 }}>
              ComfyUI · 钉扎包{' '}
              <strong>{settings?.active_workflow?.id ?? settings?.active_workflow_id}</strong>
              {settings?.active_workflow?.hash ? (
                <>
                  {' '}
                  · hash {settings.active_workflow.hash}
                </>
              ) : null}
            </p>
            <div className="rec-grid">
              <div className="rec pick">
                <strong>推荐 · 概念原画</strong>
                <br />
                txt2img_v1
              </div>
              <div className="rec">
                <strong>推荐 · 海报底图</strong>
                <br />
                （M2+）
              </div>
              <div className="rec">
                <strong>推荐 · 局部重绘</strong>
                <br />
                （M3）
              </div>
            </div>
          </section>
        )}

        {wizard === 3 && (
          <section className="step-block" id="step3">
            <div className="step-idx">Step 3 · 挑选</div>
            <h2>工作流目录与钉扎选择</h2>
            <p style={{ fontSize: 12, color: 'var(--text-faint)', margin: '12px 0 0' }}>
              当前钉扎：{settings?.active_workflow?.path ?? 'code/workflows/txt2img_v1.json'}
            </p>
            <div className="field" style={{ maxWidth: 360, marginTop: 12 }}>
              <label htmlFor="wf">工作流</label>
              <select
                id="wf"
                value={workflowId}
                onChange={(e) => setWorkflowId(e.target.value)}
              >
                {(catalog?.workflows.length ? catalog.workflows : [{ id: 'txt2img_v1', label: 'txt2img_v1', engine: 'sd15' }]).map(
                  (w) => (
                    <option key={w.id} value={w.id}>
                      {w.label ?? w.id}
                      {w.id === settings?.active_workflow_id ? ' ★' : ''}
                    </option>
                  ),
                )}
              </select>
            </div>
            {isSd15 && (
              <div className="field" style={{ maxWidth: 360, marginTop: 12 }}>
                <label htmlFor="ckpt">默认 Checkpoint（SD1.5）</label>
                <select id="ckpt" value={checkpoint} onChange={(e) => setCheckpoint(e.target.value)}>
                  <option value="">自动（Comfy 列表首个完整模型）</option>
                  {(catalog?.models.checkpoints ?? []).map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
            )}
            {!isSd15 && activePin?.engine === 'z_image_turbo' && (
              <p style={{ fontSize: 12, color: 'var(--text-muted)', marginTop: 8 }}>
                Z-Image 需 diffusion_models + text_encoders + vae 三件套。
                {catalog?.models.diffusion_models.length ? (
                  <> 已检测到 UNET：{catalog.models.diffusion_models.join('、')}</>
                ) : (
                  <> 当前 Comfy 未检测到 diffusion_models（请放入 z_image_turbo_bf16 等）</>
                )}
              </p>
            )}
            <button
              type="button"
              className="btn btn-secondary"
              style={{ marginTop: 12 }}
              disabled={busy}
              onClick={() =>
                void (async () => {
                  setBusy(true)
                  try {
                    const s = await updateSettings({
                      active_workflow_id: workflowId,
                      default_checkpoint: checkpoint,
                    })
                    setSettings(s)
                    setTestMsg('工作流与模型偏好已保存')
                  } catch (e) {
                    setTestMsg(e instanceof Error ? e.message : String(e))
                  } finally {
                    setBusy(false)
                  }
                })()
              }
            >
              保存工作流偏好
            </button>
          </section>
        )}

        <section className="step-block">
          <div className="step-idx">印前</div>
          <h2>CMYK 色彩配置（W1.5）</h2>
          <p style={{ margin: '8px 0 0', color: 'var(--text-muted)', fontSize: 13 }}>
            默认用于印刷导出 · 可在导出页单次覆盖 · FOGRA39 与 SWOP 可切换
          </p>
          <div className="field" style={{ maxWidth: 480, marginTop: 12 }}>
            <label htmlFor="cmyk-profile">默认 CMYK ICC</label>
            <select
              id="cmyk-profile"
              value={cmykProfile}
              onChange={(e) => setCmykProfile(e.target.value)}
            >
              {(cmykProfiles.length
                ? cmykProfiles
                : [
                    { id: 'iso_coated_v2', label: 'ISO Coated v2 (FOGRA39 · 欧洲)', available: false },
                    { id: 'swop', label: 'SWOP CMYK (美国网印)', available: true },
                    { id: 'custom', label: '自定义 ICC 文件', available: false },
                  ]
              ).map((p) => (
                <option key={p.id} value={p.id}>
                  {p.label}
                  {'available' in p && p.available === false ? '（未就绪）' : ''}
                </option>
              ))}
            </select>
          </div>
          <div className="field" style={{ maxWidth: 480 }}>
            <label htmlFor="cmyk-custom">自定义 ICC 路径（选「自定义」时）</label>
            <input
              id="cmyk-custom"
              value={cmykCustomPath}
              onChange={(e) => setCmykCustomPath(e.target.value)}
              placeholder="例如 C:\icc\ISOcoated_v2_eci.icc"
            />
          </div>
          <ul style={{ fontSize: 12, color: 'var(--text-faint)', margin: '8px 0 0', paddingLeft: 18 }}>
            {cmykProfiles.map((p) => (
              <li key={p.id}>
                {p.label}: {p.available ? `✓ ${p.icc_file || p.output_condition}` : `✗ ${p.hint}`}
              </li>
            ))}
          </ul>
          <div className="field" style={{ maxWidth: 480 }}>
            <label htmlFor="prompt-mode">创作台输入方式</label>
            <select
              id="prompt-mode"
              value={promptInputMode}
              onChange={(e) => setPromptInputMode(e.target.value as 'both' | 'free' | 'wizard')}
            >
              <option value="both">向导 + 自由输入（推荐）</option>
              <option value="wizard">仅向导</option>
              <option value="free">仅自由输入</option>
            </select>
          </div>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ marginTop: 12 }}
            disabled={busy}
            onClick={() =>
              void (async () => {
                setBusy(true)
                try {
                  const s = await updateSettings({
                    prepress_cmyk_profile: cmykProfile,
                    prepress_cmyk_custom_path: cmykCustomPath.trim(),
                    prompt_input_mode: promptInputMode,
                  })
                  setSettings(s)
                  setCmykProfiles(s.prepress_cmyk_profiles || [])
                  setTestMsg('印前与创作输入偏好已保存')
                } catch (e) {
                  setTestMsg(e instanceof Error ? e.message : String(e))
                } finally {
                  setBusy(false)
                }
              })()
            }
          >
            保存印前 / 创作偏好
          </button>
        </section>

        <section className="step-block" style={{ marginTop: 24 }}>
          <div className="step-idx">模型</div>
          <ModelCenterPanel
            initialModelsRoot={modelsRoot}
            initialEndpoint={modelscopeEndpoint}
            onRootSaved={(r) => setModelsRoot(r)}
          />
        </section>

        <section className="step-block">
          <div className="step-idx">系统</div>
          <h2>库根 · 主题 · 可观测</h2>
          <div
            className={`field${libError ? ' error' : ''}`}
            style={{ maxWidth: 480, marginTop: 12 }}
          >
            <label htmlFor="lib-root">库根目录</label>
            <input
              id="lib-root"
              value={libraryRoot}
              onChange={(e) => {
                setLibraryRoot(e.target.value)
                setLibError(null)
              }}
            />
            {libError && <span className="err">{libError}</span>}
          </div>
          <div className="field" style={{ maxWidth: 280 }}>
            <label htmlFor="theme">主题</label>
            <select id="theme" defaultValue="light">
              <option value="system">跟随系统</option>
              <option value="light">浅色（本方案默认皮）</option>
              <option value="dark">深色（可映射方案1皮，实现期）</option>
            </select>
          </div>
          <div style={{ marginTop: 12, display: 'flex', gap: 8 }}>
            <button
              type="button"
              className="btn btn-primary"
              disabled={busy}
              onClick={() => void onSave()}
            >
              保存设置
            </button>
          </div>
        </section>
      </div>
    </AppShell>
  )
}
