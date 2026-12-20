import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ORCH_BASE_URL } from '../../api/client'
import { fetchClipVisions, fetchControlnets, fetchIpadapters } from '../../api/models'
import { uploadRef } from '../../api/jobs'

export type ControlType = 'openpose' | 'canny' | 'scribble' | 'depth' | 'ipadapter'

export type ControlState = {
  enabled: boolean
  type: ControlType
  strength: number
  controlnet_name: string | null
  ipadapter_name: string | null
  clip_vision_name: string | null
  ref_id: string | null
}

export const DEFAULT_CONTROL: ControlState = {
  enabled: false,
  type: 'openpose',
  strength: 1.0,
  controlnet_name: null,
  ipadapter_name: null,
  clip_vision_name: null,
  ref_id: null,
}

const TYPE_LABEL: Record<ControlType, string> = {
  openpose: '姿势',
  canny: '线稿',
  scribble: '草图',
  depth: '深度',
  ipadapter: '参考像',
}

const HINT_BY_TYPE: Record<Exclude<ControlType, 'ipadapter'>, string> = {
  openpose: 'openpose',
  canny: 'canny',
  scribble: 'scribble',
  depth: 'depth',
}

type Props = {
  value: ControlState
  onChange: (next: ControlState) => void
  projectId: string | null
  sessionId: string | null
  disabled?: boolean
  unsupported?: boolean
  unsupportedReason?: string
}

export function ControlPanel({
  value,
  onChange,
  projectId,
  sessionId,
  disabled,
  unsupported,
  unsupportedReason,
}: Props) {
  const [available, setAvailable] = useState<string[]>([])
  const [clipVisions, setClipVisions] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [preview, setPreview] = useState<string | null>(null)
  const isIpa = value.type === 'ipadapter'

  useEffect(() => {
    if (unsupported) return
    setError(null)
    if (isIpa) {
      void Promise.all([fetchIpadapters(), fetchClipVisions()])
        .then(([ipa, clips]) => {
          setAvailable(ipa.items || [])
          setClipVisions(clips.items || [])
        })
        .catch((e) => setError(e instanceof Error ? e.message : String(e)))
      return
    }
    setClipVisions([])
    const hint = HINT_BY_TYPE[value.type]
    void fetchControlnets(hint)
      .then((res) => setAvailable(res.items || []))
      .catch((e) => setError(e instanceof Error ? e.message : String(e)))
  }, [unsupported, value.type, isIpa])

  useEffect(() => {
    if (unsupported || available.length === 0) return
    if (isIpa) {
      if (value.ipadapter_name && available.includes(value.ipadapter_name)) return
      onChange({ ...value, ipadapter_name: available[0] })
      return
    }
    if (value.controlnet_name && available.includes(value.controlnet_name)) return
    onChange({ ...value, controlnet_name: available[0] })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [available, unsupported, value.type, isIpa])

  useEffect(() => {
    if (!isIpa || unsupported || clipVisions.length === 0) return
    if (value.clip_vision_name && clipVisions.includes(value.clip_vision_name)) return
    onChange({ ...value, clip_vision_name: clipVisions[0] })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clipVisions, unsupported, isIpa])

  useEffect(() => {
    if (!value.ref_id || !projectId) {
      setPreview(null)
      return
    }
    setPreview(
      `${ORCH_BASE_URL}/refs/${value.ref_id}/file?project_id=${encodeURIComponent(projectId)}`,
    )
  }, [value.ref_id, projectId])

  async function onFile(file: File | null) {
    if (!file || !projectId || !sessionId) {
      setError('请先等待会话就绪再上传参考图')
      return
    }
    setUploading(true)
    setError(null)
    try {
      const res = await uploadRef(projectId, sessionId, file)
      onChange({ ...value, ref_id: res.ref_id, enabled: true })
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setUploading(false)
    }
  }

  function onTypeChange(next: ControlType) {
    onChange({
      ...value,
      type: next,
      controlnet_name: null,
      ipadapter_name: null,
      clip_vision_name: null,
      strength: next === 'ipadapter' ? 0.8 : value.strength === 0.8 ? 1.0 : value.strength,
    })
  }

  const label = TYPE_LABEL[value.type]

  if (unsupported) {
    return (
      <p style={{ fontSize: 12, color: 'var(--text-faint)', margin: '0 0 12px' }}>
        {unsupportedReason || '当前模式不支持结构控制'}
      </p>
    )
  }

  return (
    <div className="lora-panel control-panel">
      <button
        type="button"
        className="btn btn-ghost"
        style={{ width: '100%', marginBottom: 8, display: 'flex', justifyContent: 'space-between' }}
        onClick={() => setOpen((v) => !v)}
      >
        <span>
          结构控制 · {label}
          {value.enabled ? ' · 开' : ''}
        </span>
        <span>{open ? '▾' : '▸'}</span>
      </button>
      {open && (
        <>
          <label style={{ display: 'flex', gap: 8, alignItems: 'center', fontSize: 13, marginBottom: 8 }}>
            <input
              type="checkbox"
              checked={value.enabled}
              disabled={disabled}
              onChange={(e) => onChange({ ...value, enabled: e.target.checked })}
            />
            启用结构控制（同时仅一种）
          </label>
          <div className="field" style={{ marginBottom: 8 }}>
            <label>类型</label>
            <select
              value={value.type}
              disabled={disabled}
              onChange={(e) => onTypeChange(e.target.value as ControlType)}
            >
              <option value="openpose">姿势 · OpenPose</option>
              <option value="canny">线稿 · Canny</option>
              <option value="scribble">草图 · Scribble</option>
              <option value="depth">深度 · Depth</option>
              <option value="ipadapter">参考像 · IP-Adapter</option>
            </select>
          </div>
          {error && <p style={{ color: 'var(--danger)', fontSize: 12 }}>{error}</p>}
          {available.length === 0 && !error && (
            <p style={{ fontSize: 12, color: 'var(--text-muted)', margin: '0 0 8px' }}>
              {isIpa ? (
                <>
                  未检测到 IP-Adapter。请到 <Link to="/settings#models">模型中心</Link> 放入
                  models/ipadapter/（及 clip_vision）；开启后生成将拒绝而非静默降级。
                </>
              ) : (
                <>
                  未检测到 {HINT_BY_TYPE[value.type]} 类 ControlNet。请到{' '}
                  <Link to="/settings#models">模型中心</Link> 放入 models/controlnet/；开启后生成将拒绝而非静默降级。
                </>
              )}
            </p>
          )}
          <div className="field" style={{ marginBottom: 8 }}>
            <label>参考图</label>
            <input
              type="file"
              accept="image/png,image/jpeg,image/webp"
              disabled={disabled || uploading}
              onChange={(e) => void onFile(e.target.files?.[0] || null)}
            />
            {preview && (
              <img
                src={preview}
                alt={`${label}参考`}
                style={{ maxWidth: '100%', maxHeight: 120, marginTop: 8, borderRadius: 4 }}
              />
            )}
            {value.enabled && !value.ref_id && (
              <p style={{ fontSize: 12, color: 'var(--danger)', margin: '4px 0 0' }}>
                已开启{label}，请上传参考图
              </p>
            )}
          </div>
          <div className="field" style={{ marginBottom: 8 }}>
            <label>{isIpa ? 'IP-Adapter 权重' : 'ControlNet 权重'}</label>
            <select
              value={(isIpa ? value.ipadapter_name : value.controlnet_name) || ''}
              disabled={disabled || available.length === 0}
              onChange={(e) =>
                isIpa
                  ? onChange({ ...value, ipadapter_name: e.target.value || null })
                  : onChange({ ...value, controlnet_name: e.target.value || null })
              }
            >
              {available.length === 0 && <option value="">（无可用模型）</option>}
              {available.map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </div>
          {isIpa && (
            <div className="field" style={{ marginBottom: 8 }}>
              <label>CLIP Vision</label>
              <select
                value={value.clip_vision_name || ''}
                disabled={disabled || clipVisions.length === 0}
                onChange={(e) =>
                  onChange({ ...value, clip_vision_name: e.target.value || null })
                }
              >
                {clipVisions.length === 0 && <option value="">（无可用）</option>}
                {clipVisions.map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </div>
          )}
          <label style={{ fontSize: 11, display: 'block', marginBottom: 8 }}>
            强度 {value.strength.toFixed(2)}
            <input
              type="range"
              min={0}
              max={2}
              step={0.05}
              value={value.strength}
              disabled={disabled}
              onChange={(e) => onChange({ ...value, strength: Number(e.target.value) })}
            />
          </label>
        </>
      )}
    </div>
  )
}

export function controlFromUnknown(raw: unknown): ControlState {
  if (!raw || typeof raw !== 'object') return { ...DEFAULT_CONTROL }
  const o = raw as Record<string, unknown>
  if (!o.enabled) return { ...DEFAULT_CONTROL }
  const t = String(o.type || 'openpose').toLowerCase()
  const type: ControlType =
    t === 'canny' ||
    t === 'scribble' ||
    t === 'openpose' ||
    t === 'depth' ||
    t === 'ipadapter'
      ? t
      : 'openpose'
  return {
    enabled: true,
    type,
    strength:
      o.strength != null
        ? Math.max(0, Math.min(2, Number(o.strength)))
        : type === 'ipadapter'
          ? 0.8
          : 1.0,
    controlnet_name: o.controlnet_name ? String(o.controlnet_name) : null,
    ipadapter_name: o.ipadapter_name ? String(o.ipadapter_name) : null,
    clip_vision_name: o.clip_vision_name ? String(o.clip_vision_name) : null,
    ref_id: o.ref_id ? String(o.ref_id) : null,
  }
}
