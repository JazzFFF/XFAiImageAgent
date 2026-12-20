import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchLoraList } from '../../api/models'

export type LoraSelection = {
  name: string
  strength_model: number
  strength_clip: number
}

type Props = {
  value: LoraSelection[]
  onChange: (next: LoraSelection[]) => void
  disabled?: boolean
  /** Z-Image 等不支持时 */
  unsupported?: boolean
}

const MAX = 5

export function LoraPanel({ value, onChange, disabled, unsupported }: Props) {
  const [available, setAvailable] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [open, setOpen] = useState(true)

  useEffect(() => {
    if (unsupported) return
    void fetchLoraList()
      .then((res) => setAvailable(res.items || []))
      .catch((e) => setError(e instanceof Error ? e.message : String(e)))
  }, [unsupported])

  function toggle(name: string) {
    const exists = value.find((v) => v.name === name)
    if (exists) {
      onChange(value.filter((v) => v.name !== name))
      return
    }
    if (value.length >= MAX) return
    onChange([...value, { name, strength_model: 0.8, strength_clip: 0.8 }])
  }

  function patch(name: string, p: Partial<LoraSelection>) {
    onChange(value.map((v) => (v.name === name ? { ...v, ...p } : v)))
  }

  if (unsupported) {
    return (
      <p style={{ fontSize: 12, color: 'var(--text-faint)', margin: '0 0 12px' }}>
        当前引擎不支持 LoRA（请切 SD1.5）
      </p>
    )
  }

  return (
    <div className="lora-panel">
      <button
        type="button"
        className="btn btn-ghost"
        style={{ width: '100%', marginBottom: 8, display: 'flex', justifyContent: 'space-between' }}
        onClick={() => setOpen((v) => !v)}
      >
        <span>LoRA（{value.length}/{MAX}）</span>
        <span>{open ? '▾' : '▸'}</span>
      </button>
      {open && (
        <>
          {error && <p style={{ color: 'var(--danger)', fontSize: 12 }}>{error}</p>}
          {available.length === 0 && !error && (
            <p style={{ fontSize: 12, color: 'var(--text-muted)', margin: '0 0 8px' }}>
              未检测到 LoRA。可到{' '}
              <Link to="/settings#models">模型中心</Link> 导入；不影响普通文生。
            </p>
          )}
          <div className="lora-list">
            {available.map((name) => {
              const selected = value.find((v) => v.name === name)
              return (
                <div key={name} className="lora-row">
                  <label style={{ display: 'flex', gap: 8, alignItems: 'flex-start', fontSize: 12 }}>
                    <input
                      type="checkbox"
                      checked={!!selected}
                      disabled={disabled || (!selected && value.length >= MAX)}
                      onChange={() => toggle(name)}
                    />
                    <span style={{ wordBreak: 'break-all' }}>{name}</span>
                  </label>
                  {selected && (
                    <div style={{ paddingLeft: 22, marginTop: 4 }}>
                      <label style={{ fontSize: 11, display: 'block' }}>
                        model {selected.strength_model.toFixed(2)}
                        <input
                          type="range"
                          min={0}
                          max={2}
                          step={0.05}
                          value={selected.strength_model}
                          disabled={disabled}
                          onChange={(e) => patch(name, { strength_model: Number(e.target.value) })}
                        />
                      </label>
                      <label style={{ fontSize: 11, display: 'block' }}>
                        clip {selected.strength_clip.toFixed(2)}
                        <input
                          type="range"
                          min={0}
                          max={2}
                          step={0.05}
                          value={selected.strength_clip}
                          disabled={disabled}
                          onChange={(e) => patch(name, { strength_clip: Number(e.target.value) })}
                        />
                      </label>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
          {value.length > 0 && (
            <button
              type="button"
              className="btn btn-ghost"
              style={{ fontSize: 12, marginTop: 6 }}
              disabled={disabled}
              onClick={() => onChange([])}
            >
              清空 LoRA
            </button>
          )}
        </>
      )}
    </div>
  )
}

export function lorasFromUnknown(raw: unknown): LoraSelection[] {
  if (!Array.isArray(raw)) return []
  const out: LoraSelection[] = []
  for (const item of raw) {
    if (!item || typeof item !== 'object') continue
    const o = item as Record<string, unknown>
    const name = String(o.name || o.lora_name || '')
    if (!name) continue
    out.push({
      name,
      strength_model: o.strength_model != null ? Number(o.strength_model) : 0.8,
      strength_clip: o.strength_clip != null ? Number(o.strength_clip) : 0.8,
    })
  }
  return out.slice(0, MAX)
}
