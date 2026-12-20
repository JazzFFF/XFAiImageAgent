import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import {
  assetFileUrl,
  cancelJob,
  createSession,
  ensureDefaultProject,
  getJob,
  getSession,
  listAttempts,
  listMessages,
  listSessions,
  openSession,
  postMessage,
  retrySameSeed,
  setCurrentAsset,
  submitImg2Img,
  submitInpaint,
  submitTxt2Img,
  uploadMask,
  type AttemptItem,
  type Asset,
  type Job,
  type SessionSummary,
  type TuneParams,
} from '../api/jobs'
import { MaskEditor, type MaskCanvasEl } from '../features/mask/MaskEditor'
import { M2_ALIGN } from '../align-m2'
import { M3_ALIGN } from '../align-m3'
import { ApiClientError } from '../api/errors'
import { PromptWizard } from '../features/prompt/PromptWizard'
import { DEFAULT_TUNE, TunePanel, tuneFromUnknown } from '../features/tune/TunePanel'
import { LoraPanel, lorasFromUnknown, type LoraSelection } from '../features/tune/LoraPanel'
import {
  ControlPanel,
  DEFAULT_CONTROL,
  controlFromUnknown,
  type ControlState,
} from '../features/tune/ControlPanel'
import type { WizardForm } from '../api/chat'
import {
  fetchComfyCatalog,
  fetchSettings,
  type ComfyCatalog,
  type WorkflowPin,
} from '../api/settings'
import { fetchModelsInventory } from '../api/models'

void M2_ALIGN
void M3_ALIGN

type ChatLine = { id: string; role: string; text: string }
type Scene = '概念原画' | '写实' | '海报底图' | 'Z-Image Turbo'

function sceneToWorkflow(scene: Scene): string {
  if (scene === '海报底图') return 'txt2img_poster_v1'
  if (scene === 'Z-Image Turbo') return 'z_image_turbo_v1'
  return 'txt2img_v1'
}

function sceneSize(scene: Scene, pin?: WorkflowPin): { width: number; height: number } {
  if (scene === '海报底图') return { width: 512, height: 768 }
  if (scene === 'Z-Image Turbo') {
    const d = pin?.defaults
    return { width: Number(d?.width ?? 1024), height: Number(d?.height ?? 1024) }
  }
  return { width: 512, height: 512 }
}

type InputMode = 'free' | 'wizard'

const TUNE_PRESETS: Record<'更快' | '更稳' | '更优', Partial<TuneParams>> = {
  更快: { steps: 12, cfg: 5, sampler_name: 'euler', scheduler: 'normal' },
  更稳: { steps: 28, cfg: 7, sampler_name: 'dpmpp_2m', scheduler: 'karras' },
  更优: { steps: 30, cfg: 8.5, sampler_name: 'dpmpp_2m', scheduler: 'karras' },
}

function formatSessionLabel(iso?: string | null): string {
  if (!iso) return '会话'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso.slice(0, 16)
  const now = new Date()
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  const sameDay =
    d.getFullYear() === now.getFullYear() &&
    d.getMonth() === now.getMonth() &&
    d.getDate() === now.getDate()
  const yest = new Date(now)
  yest.setDate(now.getDate() - 1)
  const isYest =
    d.getFullYear() === yest.getFullYear() &&
    d.getMonth() === yest.getMonth() &&
    d.getDate() === yest.getDate()
  if (sameDay) return `今天 ${hh}:${mm}`
  if (isYest) return `昨天 ${hh}:${mm}`
  return `${d.getMonth() + 1}/${d.getDate()} ${hh}:${mm}`
}

/** 创作主台 · txt2img / img2img / inpaint + 多工作流 + W2 提示词向导 */
export function StudioPage() {
  const { ok, label, expandOn } = useConnectionStatus()
  const [prompt, setPrompt] = useState('')
  const [negativePrompt, setNegativePrompt] = useState('')
  const [wizardSteps, setWizardSteps] = useState<number | undefined>(undefined)
  const [wizardSnapshot, setWizardSnapshot] = useState<WizardForm | null>(null)
  const [wizardRestore, setWizardRestore] = useState<{
    form: Partial<WizardForm>
    key: number
  } | null>(null)
  const [inputMode, setInputMode] = useState<InputMode>('wizard')
  const [promptInputModeSetting, setPromptInputModeSetting] = useState<'both' | 'free' | 'wizard'>('both')
  const [projectId, setProjectId] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [messages, setMessages] = useState<ChatLine[]>([])
  const [job, setJob] = useState<Job | null>(null)
  const [asset, setAsset] = useState<Asset | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [seed, setSeed] = useState<number | null>(null)
  const [scene, setScene] = useState<Scene>('概念原画')
  const [catalog, setCatalog] = useState<ComfyCatalog | null>(null)
  const [workflowId, setWorkflowId] = useState('txt2img_v1')
  const [ckptName, setCkptName] = useState('')
  const [maskMode, setMaskMode] = useState(false)
  const [maskPainted, setMaskPainted] = useState(false)
  const [recentSessions, setRecentSessions] = useState<SessionSummary[]>([])
  const [attempts, setAttempts] = useState<AttemptItem[]>([])
  const [tune, setTune] = useState<TuneParams>({ ...DEFAULT_TUNE })
  const [tuneOpen, setTuneOpen] = useState(false)
  const [loraOpen, setLoraOpen] = useState(false)
  const [controlOpen, setControlOpen] = useState(true)
  const [presetName, setPresetName] = useState<'更快' | '更稳' | '更优'>('更快')
  const [loras, setLoras] = useState<LoraSelection[]>([])
  const [control, setControl] = useState<ControlState>({ ...DEFAULT_CONTROL })
  const [modelGapNote, setModelGapNote] = useState<string | null>(null)
  const maskCanvasRef = useRef<MaskCanvasEl | null>(null)
  const promptRef = useRef<HTMLTextAreaElement | null>(null)
  const pollRef = useRef<number | null>(null)

  const activePin = catalog?.workflows.find((w) => w.id === workflowId)
  const isZImage = activePin?.engine === 'z_image_turbo'
  const defaultSize = sceneSize(scene, activePin)

  useEffect(() => {
    void fetchSettings()
      .then((s) => {
        const wid = s.active_workflow_id || 'txt2img_v1'
        setCkptName(s.default_checkpoint || '')
        const mode = s.prompt_input_mode || 'both'
        setPromptInputModeSetting(mode as 'both' | 'free' | 'wizard')
        if (mode === 'free') setInputMode('free')
        else setInputMode('wizard')
        // 仅文生类可作默认钉扎；img2img/inpaint 会污染空画布生成
        if (wid === 'txt2img_poster_v1') {
          setScene('海报底图')
          setWorkflowId(wid)
        } else if (wid === 'z_image_turbo_v1') {
          setScene('Z-Image Turbo')
          setWorkflowId(wid)
        } else if (wid === 'txt2img_v1' || wid.startsWith('txt2img')) {
          setScene('概念原画')
          setWorkflowId('txt2img_v1')
        } else {
          setWorkflowId(sceneToWorkflow('概念原画'))
        }
      })
      .catch(() => undefined)
    void fetchComfyCatalog()
      .then(setCatalog)
      .catch(() => setCatalog(null))
    void fetchModelsInventory()
      .then((inv) => {
        if (!inv.gaps.has_any_checkpoint) {
          setModelGapNote('未检测到 Checkpoint。可到设置 · 模型中心配置路径或导入。')
        } else if (!inv.gaps.pose_ready) {
          setModelGapNote('姿势 ControlNet 尚未就绪（不影响当前文生）。需要时可到模型中心准备。')
        } else if (inv.gaps.missing_count > 0) {
          setModelGapNote(`推荐清单缺 ${inv.gaps.missing_count} 项（后续 LoRA/结构控制会用到）。`)
        } else {
          setModelGapNote(null)
        }
      })
      .catch(() => setModelGapNote(null))
  }, [])

  useEffect(() => {
    setWorkflowId(sceneToWorkflow(scene))
    const sz = sceneSize(scene, catalog?.workflows.find((w) => w.id === sceneToWorkflow(scene)))
    setTune((t) => ({ ...t, width: sz.width, height: sz.height }))
  }, [scene, catalog])

  const refreshRecent = useCallback(async (pid: string, sid?: string | null) => {
    try {
      const list = await listSessions(pid, 12)
      setRecentSessions(list.items)
      if (sid) {
        const att = await listAttempts(sid, 24)
        setAttempts(att.items)
      }
    } catch {
      /* ignore */
    }
  }, [])

  const loadSessionIntoStudio = useCallback(async (sid: string, opts?: { announce?: string }) => {
    await openSession(sid)
    setSessionId(sid)
    sessionStorage.setItem('xfai_session_id', sid)
    const detail = await getSession(sid)
    setAsset(detail.asset)
    setAttempts(detail.attempts)
    const msgs = await listMessages(sid)
    const lines = msgs.items.map((m) => ({ id: m.id, role: m.role, text: m.text }))
    setMessages(
      lines.length
        ? lines
        : [
            {
              id: 'sys',
              role: 'assistant',
              text:
                opts?.announce ||
                '已恢复上次会话。右侧「最近」可点历史图复用；需要空白画布请点「新建会话」。',
            },
          ],
    )
    setMaskMode(false)
    setMaskPainted(false)
    setJob(null)
    setError(null)
  }, [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const pid = await ensureDefaultProject()
        if (cancelled) return
        setProjectId(pid)
        const settings = await fetchSettings()
        let sid = (settings.last_session_id || '').trim()
        if (sid) {
          try {
            const detail = await getSession(sid)
            if (detail.session.project_id !== pid) sid = ''
          } catch {
            sid = ''
          }
        }
        if (!sid) {
          const s = await createSession(pid)
          if (cancelled) return
          sid = s.session.id
          await loadSessionIntoStudio(sid, {
            announce:
              '不会写提示词？用下方「向导」分步描述；会写可切「自由输入」。有主图后可改图或蒙版局部重绘。',
          })
        } else if (!cancelled) {
          await loadSessionIntoStudio(sid)
        }
        if (cancelled) return
        await refreshRecent(pid, sid)
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e))
      }
    })()
    return () => {
      cancelled = true
      if (pollRef.current) window.clearInterval(pollRef.current)
    }
  }, [loadSessionIntoStudio, refreshRecent])

  const stopPoll = useCallback(() => {
    if (pollRef.current) {
      window.clearInterval(pollRef.current)
      pollRef.current = null
    }
  }, [])

  const startPoll = useCallback(
    (jobId: string) => {
      stopPoll()
      pollRef.current = window.setInterval(() => {
        void (async () => {
          try {
            const res = await getJob(jobId)
            setJob(res.job)
            if (res.asset) setAsset(res.asset)
            if (['success', 'failed', 'cancelled', 'interrupted'].includes(res.job.status)) {
              stopPoll()
              setBusy(false)
              if (projectId && sessionId) void refreshRecent(projectId, sessionId)
              if (res.job.status === 'success' && res.asset) {
                setMaskMode(false)
                setMaskPainted(false)
                setMessages((prev) => [
                  ...prev,
                  {
                    id: `a-${res.asset!.id}`,
                    role: 'assistant',
                    text: `已落盘 · ${res.job.type} · 种子 ${res.job.seed ?? '—'} · sha ${res.asset!.sha256.slice(0, 12)}… · ${res.job.workflow_id}`,
                  },
                ])
              } else if (res.job.status !== 'success') {
                setError(res.job.progress?.detail || res.job.error_code || '生成失败')
                setMessages((prev) => [
                  ...prev,
                  {
                    id: `e-${jobId}`,
                    role: 'assistant',
                    text: `失败：${res.job.progress?.detail || res.job.error_code}`,
                  },
                ])
              }
            }
          } catch {
            /* keep polling */
          }
        })()
      }, 1200)
    },
    [stopPoll, projectId, sessionId, refreshRecent],
  )

  async function enqueueAfterSubmit(
    submitted: { job_id: string; seed: number },
    note: string,
  ) {
    setSeed(submitted.seed)
    setPrompt('')
    if (sessionId) {
      const msgs = await listMessages(sessionId)
      setMessages(msgs.items.map((m) => ({ id: m.id, role: m.role, text: m.text })))
    }
    startPoll(submitted.job_id)
    setMessages((prev) => [
      ...prev,
      {
        id: `q-${submitted.job_id}`,
        role: 'assistant',
        text: `${note} · job ${submitted.job_id.slice(0, 8)}… · 种子 ${submitted.seed}`,
      },
    ])
  }

  async function onGenerate(override?: {
    prompt: string
    negative?: string
    summary?: string
    steps?: number
    wizard?: WizardForm
  }) {
    setError(null)
    const text = (override?.prompt ?? prompt).trim()
    if (!text) {
      setError('提示词不能为空')
      return
    }
    if (ok !== true || !projectId || !sessionId) {
      setError(ok === null ? '连接状态检查中，请稍后再试' : '请先测通 Comfy 并等待会话就绪')
      return
    }
    const wizardPayload = override?.wizard ?? wizardSnapshot ?? undefined
    if (wizardPayload) setWizardSnapshot(wizardPayload)
    const steps = override?.steps ?? wizardSteps ?? tune.steps
    const tunePayload: TuneParams = {
      ...tune,
      steps: steps || tune.steps,
      width: tune.width ?? defaultSize.width,
      height: tune.height ?? defaultSize.height,
      denoise: maskMode ? tune.denoise ?? 0.85 : tune.denoise ?? 0.65,
    }
    if (tunePayload.seed == null) delete tunePayload.seed
    const loraPayload = isZImage ? [] : loras
    const controlPayload =
      !isZImage && !maskMode && control.enabled
        ? {
            type: control.type,
            enabled: true,
            strength: control.strength,
            controlnet_name: control.controlnet_name,
            ipadapter_name: control.ipadapter_name,
            clip_vision_name: control.clip_vision_name,
            ref_id: control.ref_id,
          }
        : undefined
    if (controlPayload && !controlPayload.ref_id) {
      setError('[REF_REQUIRED] 已开启结构控制，请先上传参考图')
      return
    }
    setBusy(true)
    try {
      await postMessage(sessionId, override?.summary ?? text)
      setMessages((prev) => [...prev, { id: `u-${Date.now()}`, role: 'user', text: override?.summary ?? text }])

      if (maskMode) {
        if (!asset) {
          setBusy(false)
          setError('无主资产，无法局部重绘')
          return
        }
        if (!maskPainted) {
          setBusy(false)
          setError('[MASK_REQUIRED] 请先涂抹蒙版，禁止静默转全局')
          return
        }
        const blob = await maskCanvasRef.current?.__exportMask?.()
        if (!blob) {
          setBusy(false)
          setError('[MASK_REQUIRED] 蒙版导出失败')
          return
        }
        const up = await uploadMask(projectId, sessionId, blob)
        const submitted = await submitInpaint({
          session_id: sessionId,
          project_id: projectId,
          prompt: text,
          mask_id: up.mask_id,
          source_asset_id: asset.id,
          denoise: tunePayload.denoise,
          client_request_id: crypto.randomUUID(),
          wizard: wizardPayload || undefined,
          tune: tunePayload,
          loras: loraPayload.length ? loraPayload : undefined,
        })
        await enqueueAfterSubmit(submitted, '局部重绘已入队')
        return
      }

      if (asset) {
        const submitted = await submitImg2Img({
          session_id: sessionId,
          project_id: projectId,
          prompt: text,
          source_asset_id: asset.id,
          denoise: tunePayload.denoise,
          client_request_id: crypto.randomUUID(),
          wizard: wizardPayload || undefined,
          tune: tunePayload,
          loras: loraPayload.length ? loraPayload : undefined,
          control: controlPayload,
          ref_id: controlPayload?.ref_id || undefined,
        })
        await enqueueAfterSubmit(submitted, '全局重绘已入队')
        return
      }

      setAsset(null)
      const neg = override?.negative ?? negativePrompt
      const submitted = await submitTxt2Img({
        session_id: sessionId,
        project_id: projectId,
        prompt: text,
        negative: neg || undefined,
        seed: tunePayload.seed ?? undefined,
        client_request_id: crypto.randomUUID(),
        width: tunePayload.width,
        height: tunePayload.height,
        steps: tunePayload.steps,
        workflow_id: workflowId,
        ckpt_name: ckptName || undefined,
        wizard: wizardPayload || undefined,
        tune: tunePayload,
        loras: loraPayload.length ? loraPayload : undefined,
        control: controlPayload,
        ref_id: controlPayload?.ref_id || undefined,
      })
      await enqueueAfterSubmit(submitted, '文生已入队')
    } catch (e) {
      setBusy(false)
      const msg =
        e instanceof ApiClientError ? `[${e.code}] ${e.message}` : e instanceof Error ? e.message : String(e)
      setError(msg)
    }
  }

  async function onNewSession() {
    if (!projectId || busy) return
    setError(null)
    try {
      const s = await createSession(projectId)
      await loadSessionIntoStudio(s.session.id, {
        announce: '新会话已创建 · 空画布。旧会话仍在「最近」中。',
      })
      setPrompt('')
      setNegativePrompt('')
      setWizardSnapshot(null)
      setSeed(null)
      await refreshRecent(projectId, s.session.id)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  function applyWizardFromHistory(wiz: Record<string, unknown> | null | undefined) {
    if (!wiz || typeof wiz !== 'object') return
    const form: Partial<WizardForm> = {
      subject: String(wiz.subject ?? ''),
      style: String(wiz.style ?? ''),
      composition: String(wiz.composition ?? ''),
      lighting: String(wiz.lighting ?? ''),
      color_mood: String(wiz.color_mood ?? ''),
      purpose: String(wiz.purpose ?? ''),
      extra: String(wiz.extra ?? ''),
    }
    setWizardSnapshot({
      subject: form.subject || '',
      style: form.style || '写实摄影',
      composition: form.composition || '近景特写',
      lighting: form.lighting || '自然光',
      color_mood: form.color_mood || '暖色',
      purpose: form.purpose || '通用',
      extra: form.extra || '',
    })
    setWizardRestore({ form, key: Date.now() })
    if (promptInputModeSetting !== 'free') setInputMode('wizard')
  }

  async function onReuseAttempt(item: AttemptItem) {
    setError(null)
    if (!sessionId) return
    const p = (item.prompt || '').trim()
    if (p) setPrompt(p)
    if (item.negative) setNegativePrompt(String(item.negative))
    if (item.seed != null) setSeed(item.seed)
    applyWizardFromHistory(item.wizard)
    const restored = tuneFromUnknown(item.tune)
    if (restored) {
      setTune((t) => ({ ...t, ...restored }))
      setTuneOpen(true)
    }
    const restoredLoras = lorasFromUnknown(item.loras)
    if (restoredLoras.length) setLoras(restoredLoras)
    const restoredControl = controlFromUnknown(item.control)
    setControl(restoredControl)
    if (restoredControl.enabled && !restoredControl.ref_id) {
      setMessages((prev) => [
        ...prev,
        {
          id: `ctrl-miss-${item.id}`,
          role: 'assistant',
          text: '历史含姿势控制，但参考图需重新上传后再生成。',
        },
      ])
    }

    if (item.kind === 'asset' && item.asset && item.status === 'success' && !item.path_missing) {
      try {
        const res = await setCurrentAsset(sessionId, item.asset.id)
        setAsset(res.asset)
        setMaskMode(false)
        setMaskPainted(false)
        setMessages((prev) => [
          ...prev,
          {
            id: `reuse-${item.id}`,
            role: 'assistant',
            text: `已复用历史图为主图，并回填提示词${item.wizard ? '与向导字段' : ''}。确认后点生成。`,
          },
        ])
        if (projectId) void refreshRecent(projectId, sessionId)
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e))
      }
      return
    }

    // 失败尝试：只回填，不设主图
    setMessages((prev) => [
      ...prev,
      {
        id: `fail-${item.id}`,
        role: 'assistant',
        text: `已回填失败尝试参数（未改主图）。原因：${item.error_detail || item.error_code || item.status}`,
      },
    ])
    if (item.status !== 'success') {
      setError(item.error_detail || item.error_code || '该次尝试失败')
    }
  }

  async function onOpenRecentSession(sid: string) {
    if (!projectId || sid === sessionId || busy) return
    try {
      await loadSessionIntoStudio(sid)
      await refreshRecent(projectId, sid)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  async function onCancel() {
    if (!job?.id) return
    await cancelJob(job.id)
    stopPoll()
    setBusy(false)
  }

  async function onRetrySeed() {
    if (!job?.id || job.status !== 'success') return
    setError(null)
    setBusy(true)
    try {
      const submitted = await retrySameSeed(job.id)
      setSeed(submitted.seed)
      startPoll(submitted.job_id)
      setMessages((prev) => [
        ...prev,
        {
          id: `r-${submitted.job_id}`,
          role: 'assistant',
          text: `同种子重试 · job ${submitted.job_id.slice(0, 8)}… · 种子 ${submitted.seed}`,
        },
      ])
    } catch (e) {
      setBusy(false)
      setError(e instanceof Error ? e.message : String(e))
    }
  }

  function toggleMaskMode() {
    if (!asset) {
      setError('请先有一张主图再进入蒙版模式')
      return
    }
    setMaskMode((v) => !v)
    setMaskPainted(false)
    setError(null)
  }

  const phase = job?.progress?.phase
  const percent = job?.progress?.percent ?? 0
  const loading = busy || job?.status === 'running' || job?.status === 'pending'
  const primaryLabel = maskMode ? '局部重绘' : asset ? '全局重绘' : '生成'

  return (
    <AppShell connectionOk={ok} connectionLabel={label}>
      <div className="workspace studio-v2">
        <aside className="chat-rail" aria-label="对话">
          <div className="rail-head">
            <h2>对话</h2>
            <button
              type="button"
              className="btn btn-ghost"
              style={{ padding: '4px 8px', fontSize: 12 }}
              disabled={loading}
              onClick={() => setPrompt('')}
            >
              清空
            </button>
          </div>
          {!maskMode && promptInputModeSetting === 'both' && (
            <div className="mode-chips" role="group" aria-label="输入模式">
              <button
                type="button"
                className="chip"
                aria-pressed={inputMode === 'wizard'}
                onClick={() => setInputMode('wizard')}
              >
                向导
              </button>
              <button
                type="button"
                className="chip"
                aria-pressed={inputMode === 'free'}
                onClick={() => setInputMode('free')}
              >
                自由
              </button>
            </div>
          )}
          <div className="stream">
            {messages.length === 0 && !error && (
              <div className="bubble">欢迎。描述画面后点生成；也可先在右侧调规格。</div>
            )}
            {messages.map((m) => (
              <div key={m.id} className={`bubble${m.role === 'user' ? ' me' : ''}`}>
                {m.text}
              </div>
            ))}
            {error && (
              <div className="bubble" style={{ borderColor: 'var(--danger)' }}>
                {error}
              </div>
            )}
          </div>
          <div className="compose">
            {(inputMode === 'wizard' || promptInputModeSetting === 'wizard') && !maskMode ? (
              <PromptWizard
                scene={scene}
                disabled={ok !== true || loading}
                initialForm={wizardRestore?.form}
                restoreKey={wizardRestore?.key}
                onFormChange={setWizardSnapshot}
                onApply={({ prompt: p, negative, summary, steps, wizard }) => {
                  setPrompt(p)
                  setNegativePrompt(negative)
                  setWizardSteps(steps)
                  setWizardSnapshot(wizard)
                  if (steps) setTune((t) => ({ ...t, steps }))
                  setInputMode('free')
                  setMessages((prev) => [
                    ...prev,
                    { id: `w-${Date.now()}`, role: 'assistant', text: `向导已合成：${summary}` },
                  ])
                }}
                onApplyAndGenerate={({ prompt: p, negative, summary, steps, wizard }) => {
                  setPrompt(p)
                  setNegativePrompt(negative)
                  setWizardSteps(steps)
                  setWizardSnapshot(wizard)
                  if (steps) setTune((t) => ({ ...t, steps }))
                  // 与「仅应用」一致：切回自由输入，避免主「生成」键一直灰掉
                  setInputMode('free')
                  void onGenerate({ prompt: p, negative, summary, steps, wizard })
                }}
              />
            ) : (
              <>
                <textarea
                  ref={promptRef}
                  placeholder="继续改图，或描述新画面…"
                  value={prompt}
                  disabled={ok !== true || loading}
                  onChange={(e) => setPrompt(e.target.value)}
                  aria-label="提示词"
                />
                {!asset && negativePrompt && (
                  <p style={{ fontSize: 11, color: 'var(--text-faint)', margin: 0 }}>
                    negative（向导）: {negativePrompt.slice(0, 80)}
                    {negativePrompt.length > 80 ? '…' : ''}
                  </p>
                )}
              </>
            )}
            <div className="compose-actions">
              <label style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                <input type="checkbox" checked={expandOn} readOnly /> 扩写
              </label>
              {maskMode && (
                <span className={`pill ${maskPainted ? 'pill-ok' : 'pill-run'}`}>
                  {maskPainted ? '蒙版已绘' : '待涂抹蒙版'}
                </span>
              )}
              <div style={{ flex: 1 }} />
              <button
                type="button"
                className="btn btn-primary"
                disabled={
                  ok !== true ||
                  loading ||
                  (maskMode && !maskPainted) ||
                  ((inputMode === 'wizard' || promptInputModeSetting === 'wizard') && !maskMode)
                }
                onClick={() => void onGenerate()}
              >
                {primaryLabel}
              </button>
            </div>
          </div>
        </aside>

        <div className="canvas-col-v2">
          <div className="canvas-stage-v2">
            {!maskMode && (
              <div className="tool-float" role="toolbar" aria-label="画布工具">
                <button
                  type="button"
                  className="btn btn-ghost"
                  disabled={!asset || loading}
                  onClick={toggleMaskMode}
                >
                  蒙版
                </button>
                <button type="button" className="btn btn-ghost" aria-pressed disabled>
                  等比
                </button>
                <button type="button" className="btn btn-ghost" disabled>
                  适应
                </button>
              </div>
            )}

            {maskMode && (
              <div style={{ position: 'absolute', right: 16, top: 16, zIndex: 4 }}>
                <span className="pill pill-run" style={{ marginRight: 8 }}>
                  蒙版模式
                </span>
                <button type="button" className="btn btn-ghost" onClick={() => setMaskMode(false)}>
                  退出蒙版
                </button>
              </div>
            )}

            {!loading && asset && !maskMode && (
              <div className="art-frame" aria-label="主图预览">
                <img src={assetFileUrl(asset.id)} alt="生成结果" />
                <div className="cap">
                  v · {asset.w ?? '?'}×{asset.h ?? '?'} · 预览
                </div>
              </div>
            )}

            {!loading && asset && maskMode && (
              <MaskEditor
                imageUrl={assetFileUrl(asset.id)}
                enabled
                onPaintedChange={setMaskPainted}
                canvasRefOut={maskCanvasRef}
              />
            )}

            {!loading && !asset && (
              <div className="empty-hero">
                <div className="frame-dash">
                  {ok === null ? '检查中' : ok ? '尚无主图' : '未连接'}
                </div>
                <h3>
                  {ok === null
                    ? '正在检查 Comfy 连接…'
                    : ok
                      ? '从左侧描述开始第一张'
                      : '尚未测通 ComfyUI'}
                </h3>
                <p>
                  {ok === null
                    ? '请稍候；若长时间无结果请确认编排服务 :8101 已启动'
                    : ok
                      ? '导出与局部重绘将在有成功版本后解锁'
                      : '生成入口已禁用，请先完成连接测通'}
                </p>
                {ok === true ? (
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => {
                      setInputMode('free')
                      promptRef.current?.focus()
                    }}
                  >
                    去写提示词
                  </button>
                ) : ok === false ? (
                  <Link className="btn btn-primary" to="/settings">
                    前往设置连接
                  </Link>
                ) : null}
              </div>
            )}
          </div>
          {loading && (
            <div className="progress-strip" aria-live="polite">
              <span>
                {phase === 'queued' || job?.status === 'pending' ? '排队中' : '生成中'} {percent}%
              </span>
              <div className="progress-bar">
                <span style={{ width: `${Math.min(100, Math.max(4, percent))}%` }} />
              </div>
              <button
                type="button"
                className="btn btn-ghost"
                style={{ padding: '4px 10px' }}
                onClick={() => void onCancel()}
              >
                取消
              </button>
            </div>
          )}
        </div>

        <aside className="spec-rail" aria-label="规格">
          {modelGapNote && (
            <div className="spec-card model-gap-banner" role="status" style={{ marginBottom: 0 }}>
              <p style={{ margin: '0 0 8px', fontSize: 12 }}>{modelGapNote}</p>
              <Link className="btn btn-secondary" style={{ width: '100%', fontSize: 12 }} to="/settings#models">
                打开模型中心
              </Link>
            </div>
          )}

          <div className="spec-card">
            <h3>最近</h3>
            <button
              type="button"
              className="btn btn-secondary"
              style={{ width: '100%' }}
              disabled={busy || !projectId}
              onClick={() => void onNewSession()}
            >
              新建会话
            </button>
            {attempts.length === 0 && (
              <p style={{ fontSize: 11, color: 'var(--text-faint)', margin: '8px 0 0' }}>
                本会话尚无成功记录
              </p>
            )}
            <div className="hist-grid" aria-label="本会话尝试" style={{ marginTop: 8 }}>
              {attempts.slice(0, 12).map((it) => {
                const okImg =
                  it.kind === 'asset' && it.asset && it.status === 'success' && !it.path_missing
                return (
                  <button
                    key={`${it.kind}-${it.id}`}
                    type="button"
                    className={`hist-thumb${it.is_current ? ' on' : ''}${okImg ? '' : ' fail'}`}
                    title={
                      okImg
                        ? it.prompt || '成功图 · 点击复用'
                        : `失败 · ${it.error_detail || it.error_code || it.status}`
                    }
                    disabled={busy}
                    onClick={() => void onReuseAttempt(it)}
                  >
                    {okImg && it.asset ? (
                      <img src={assetFileUrl(it.asset.id)} alt="" />
                    ) : (
                      <span className="hist-fail-label">失败</span>
                    )}
                  </button>
                )
              })}
            </div>
            {recentSessions.length > 0 && (
              <div className="session-list">
                {recentSessions.slice(0, 6).map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    className="session-item"
                    aria-current={s.id === sessionId ? 'true' : undefined}
                    disabled={busy}
                    onClick={() => void onOpenRecentSession(s.id)}
                  >
                    <span className="session-dot">
                      {s.cover ? <img src={assetFileUrl(s.cover.id)} alt="" /> : null}
                    </span>
                    <span>
                      <strong>{formatSessionLabel(s.created_at)}</strong>
                      <br />
                      <span className="meta">
                        {s.id === sessionId ? '当前 · ' : ''}
                        {s.asset_count ? `${s.asset_count}图` : '无图'}
                        {s.failed_count ? ` · ${s.failed_count}败` : ''}
                      </span>
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="spec-card">
            <h3>{maskMode ? '局部重绘' : '规格'}</h3>
            {maskMode ? (
              <p style={{ fontSize: 13, color: 'var(--text-muted)', margin: 0 }}>
                缺蒙版时按钮拒绝并提示，不静默转全局。
              </p>
            ) : (
              <>
                <div className="field" style={{ marginBottom: 10 }}>
                  <label>场景 / 引擎</label>
                  <select
                    value={scene}
                    disabled={loading || !!asset}
                    onChange={(e) => setScene(e.target.value as Scene)}
                  >
                    <option value="概念原画">概念原画 · SD1.5</option>
                    <option value="写实">写实 · SD1.5</option>
                    <option value="海报底图">海报底图 · SD1.5</option>
                    <option value="Z-Image Turbo">Z-Image Turbo · 快速</option>
                  </select>
                </div>
                <div className="seg-preset" role="group" aria-label="画质预设">
                  {(['更快', '更稳', '更优'] as const).map((name) => (
                    <button
                      key={name}
                      type="button"
                      aria-pressed={presetName === name}
                      disabled={loading}
                      onClick={() => {
                        setPresetName(name)
                        setTune((t) => ({ ...t, ...TUNE_PRESETS[name] }))
                      }}
                    >
                      {name}
                    </button>
                  ))}
                </div>
                {!asset && !isZImage && (
                  <div className="field" style={{ marginBottom: 8 }}>
                    <label>Checkpoint</label>
                    <select
                      value={ckptName}
                      disabled={loading}
                      onChange={(e) => setCkptName(e.target.value)}
                    >
                      <option value="">自动</option>
                      {(catalog?.models.checkpoints ?? []).map((c) => (
                        <option key={c} value={c}>
                          {c}
                        </option>
                      ))}
                    </select>
                  </div>
                )}
                {!asset && isZImage && (
                  <div className="field" style={{ marginBottom: 8 }}>
                    <label>Z-Image 模型</label>
                    <input
                      value={
                        catalog?.models.diffusion_models.length
                          ? catalog.models.diffusion_models.join(' · ')
                          : '未检测到 diffusion_models'
                      }
                      readOnly
                    />
                  </div>
                )}
                <div className="field" style={{ marginBottom: 8 }}>
                  <label>尺寸</label>
                  <input
                    value={
                      asset
                        ? `${asset.w ?? '?'}×${asset.h ?? '?'}`
                        : `${tune.width ?? defaultSize.width}×${tune.height ?? defaultSize.height}`
                    }
                    readOnly
                  />
                </div>
                <div className="field">
                  <label>种子</label>
                  <input value={tune.seed ?? seed ?? '随机'} readOnly />
                </div>
              </>
            )}
          </div>

          <div className="spec-card">
            <button
              type="button"
              className="acc-toggle"
              aria-expanded={tuneOpen}
              onClick={() => setTuneOpen((v) => !v)}
            >
              画质调参 <span className="chev">{tuneOpen ? '▾' : '▸'}</span>
            </button>
            {tuneOpen && (
              <div className="acc-body">
                <TunePanel
                  value={tune}
                  onChange={setTune}
                  disabled={loading}
                  hasAsset={!!asset}
                  maskMode={maskMode}
                />
              </div>
            )}
          </div>

          <div className="spec-card">
            <button
              type="button"
              className="acc-toggle"
              aria-expanded={loraOpen}
              onClick={() => setLoraOpen((v) => !v)}
            >
              LoRA <span className="chev">{loraOpen ? '▾' : '▸'}</span>
            </button>
            {loraOpen && (
              <div className="acc-body">
                <LoraPanel
                  value={loras}
                  onChange={setLoras}
                  disabled={loading}
                  unsupported={isZImage}
                />
              </div>
            )}
          </div>

          <div className="spec-card">
            <button
              type="button"
              className="acc-toggle"
              aria-expanded={controlOpen}
              onClick={() => setControlOpen((v) => !v)}
            >
              结构控制 <span className="chev">{controlOpen ? '▾' : '▸'}</span>
            </button>
            {controlOpen && (
              <div className="acc-body">
                <ControlPanel
                  value={control}
                  onChange={setControl}
                  projectId={projectId}
                  sessionId={sessionId}
                  disabled={loading}
                  unsupported={isZImage || maskMode}
                  unsupportedReason={
                    maskMode
                      ? '局部重绘本波次暂不支持结构控制'
                      : isZImage
                        ? 'Z-Image Turbo 不支持结构控制（请切 SD1.5）'
                        : undefined
                  }
                />
              </div>
            )}
          </div>

          <div className="spec-card">
            <h3>快捷</h3>
            {!maskMode && (
              <button
                type="button"
                className="btn btn-secondary"
                style={{ width: '100%', marginBottom: 8 }}
                disabled={loading || !asset || ok !== true}
                onClick={() => {
                  if (!prompt.trim()) setPrompt('refine details, higher quality, keep composition')
                  window.setTimeout(() => void onGenerate(), 0)
                }}
              >
                全局重绘
              </button>
            )}
            <button
              type="button"
              className="btn btn-secondary"
              style={{ width: '100%', marginBottom: 8 }}
              disabled={loading || job?.status !== 'success'}
              onClick={() => void onRetrySeed()}
            >
              同种子重试
            </button>
            <Link
              className="btn btn-secondary"
              style={{ width: '100%', marginBottom: 8 }}
              to={sessionId ? `/versions?session=${sessionId}` : '/versions'}
            >
              打开版本轨
            </Link>
            <Link className="btn btn-secondary" style={{ width: '100%' }} to="/queue">
              查看队列
            </Link>
          </div>
        </aside>
      </div>
    </AppShell>
  )
}
