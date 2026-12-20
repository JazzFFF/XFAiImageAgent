import type { TuneParams } from '../../api/jobs'

export const TUNE_SAMPLERS = [
  'euler',
  'euler_ancestral',
  'dpmpp_2m',
  'dpmpp_2m_sde',
  'dpmpp_sde',
  'ddim',
  'uni_pc',
] as const

export const TUNE_SCHEDULERS = ['normal', 'karras', 'exponential', 'simple'] as const

export const DEFAULT_TUNE: TuneParams = {
  steps: 20,
  cfg: 7,
  sampler_name: 'euler',
  scheduler: 'normal',
  width: 512,
  height: 512,
  denoise: 0.65,
  seed: null,
}

const PRESETS: Record<string, Partial<TuneParams>> = {
  更快: { steps: 12, cfg: 5, sampler_name: 'euler', scheduler: 'normal' },
  更稳: { steps: 28, cfg: 7, sampler_name: 'dpmpp_2m', scheduler: 'karras' },
  更优: { steps: 30, cfg: 8.5, sampler_name: 'dpmpp_2m', scheduler: 'karras' },
}

type Props = {
  value: TuneParams
  onChange: (next: TuneParams) => void
  disabled?: boolean
  /** 有主图时：尺寸只读，突出 denoise */
  hasAsset?: boolean
  maskMode?: boolean
}

export function TunePanel({ value, onChange, disabled, hasAsset, maskMode }: Props) {
  function patch(p: Partial<TuneParams>) {
    onChange({ ...value, ...p })
  }

  return (
    <div className="tune-panel">
      <div className="wizard-h" style={{ marginBottom: 10 }}>
        {Object.keys(PRESETS).map((name) => (
          <button
            key={name}
            type="button"
            className="btn btn-ghost"
            style={{ fontSize: 12, padding: '4px 8px' }}
            disabled={disabled}
            onClick={() => patch(PRESETS[name])}
          >
            {name}
          </button>
        ))}
      </div>

      {!hasAsset && (
        <div className="field" style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
          <div>
            <label>宽</label>
            <input
              type="number"
              min={64}
              max={2048}
              step={64}
              value={value.width ?? 512}
              disabled={disabled}
              onChange={(e) => patch({ width: Number(e.target.value) || 512 })}
            />
          </div>
          <div>
            <label>高</label>
            <input
              type="number"
              min={64}
              max={2048}
              step={64}
              value={value.height ?? 512}
              disabled={disabled}
              onChange={(e) => patch({ height: Number(e.target.value) || 512 })}
            />
          </div>
        </div>
      )}

      <div className="field">
        <label>步数 steps · {value.steps ?? 20}</label>
        <input
          type="range"
          min={1}
          max={50}
          value={value.steps ?? 20}
          disabled={disabled}
          onChange={(e) => patch({ steps: Number(e.target.value) })}
        />
      </div>

      <div className="field">
        <label>CFG · {value.cfg ?? 7}</label>
        <input
          type="range"
          min={1}
          max={20}
          step={0.5}
          value={value.cfg ?? 7}
          disabled={disabled}
          onChange={(e) => patch({ cfg: Number(e.target.value) })}
        />
      </div>

      <div className="field">
        <label>采样器</label>
        <select
          value={value.sampler_name ?? 'euler'}
          disabled={disabled}
          onChange={(e) => patch({ sampler_name: e.target.value })}
        >
          {TUNE_SAMPLERS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <div className="field">
        <label>调度</label>
        <select
          value={value.scheduler ?? 'normal'}
          disabled={disabled}
          onChange={(e) => patch({ scheduler: e.target.value })}
        >
          {TUNE_SCHEDULERS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <div className="field">
        <label>种子（空=随机）</label>
        <input
          type="number"
          placeholder="随机"
          value={value.seed ?? ''}
          disabled={disabled}
          onChange={(e) => {
            const v = e.target.value
            patch({ seed: v === '' ? null : Number(v) })
          }}
        />
      </div>

      {(hasAsset || maskMode) && (
        <div className="field">
          <label>
            {maskMode ? '局部' : '全局'} denoise · {(value.denoise ?? (maskMode ? 0.85 : 0.65)).toFixed(2)}
          </label>
          <input
            type="range"
            min={0.05}
            max={1}
            step={0.05}
            value={value.denoise ?? (maskMode ? 0.85 : 0.65)}
            disabled={disabled}
            onChange={(e) => patch({ denoise: Number(e.target.value) })}
          />
        </div>
      )}
    </div>
  )
}

export function tuneFromUnknown(raw: unknown): Partial<TuneParams> | null {
  if (!raw || typeof raw !== 'object') return null
  const o = raw as Record<string, unknown>
  const out: Partial<TuneParams> = {}
  if (o.steps != null) out.steps = Number(o.steps)
  if (o.cfg != null) out.cfg = Number(o.cfg)
  if (typeof o.sampler_name === 'string') out.sampler_name = o.sampler_name
  if (typeof o.scheduler === 'string') out.scheduler = o.scheduler
  if (o.width != null) out.width = Number(o.width)
  if (o.height != null) out.height = Number(o.height)
  if (o.denoise != null) out.denoise = Number(o.denoise)
  if (o.seed != null && o.seed !== '') out.seed = Number(o.seed)
  return out
}
