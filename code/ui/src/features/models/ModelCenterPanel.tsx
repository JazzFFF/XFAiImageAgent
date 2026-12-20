import { useCallback, useEffect, useRef, useState } from 'react'
import {
  fetchModelsInventory,
  importModelsZip,
  startModelDownload,
  type ModelsInventory,
} from '../../api/models'
import { updateSettings } from '../../api/settings'
import { ApiClientError } from '../../api/errors'

type Props = {
  /** 初始 models 根（来自 settings） */
  initialModelsRoot?: string
  initialEndpoint?: string
  onRootSaved?: (root: string) => void
}

export function ModelCenterPanel({
  initialModelsRoot = '',
  initialEndpoint = 'https://www.modelscope.cn',
  onRootSaved,
}: Props) {
  const [inv, setInv] = useState<ModelsInventory | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [modelsRoot, setModelsRoot] = useState(initialModelsRoot)
  const [endpoint, setEndpoint] = useState(initialEndpoint)
  const [msg, setMsg] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  const reload = useCallback(async () => {
    setError(null)
    try {
      const data = await fetchModelsInventory()
      setInv(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    }
  }, [])

  useEffect(() => {
    setModelsRoot(initialModelsRoot)
  }, [initialModelsRoot])

  useEffect(() => {
    void reload()
  }, [reload])

  async function savePaths() {
    setBusy(true)
    setMsg(null)
    try {
      await updateSettings({
        comfy_models_root: modelsRoot.trim(),
        modelscope_endpoint: endpoint.trim() || 'https://www.modelscope.cn',
      })
      onRootSaved?.(modelsRoot.trim())
      setMsg('路径已保存')
      await reload()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function onDownload(id: string) {
    setBusy(true)
    setMsg(null)
    setError(null)
    try {
      const res = await startModelDownload(id)
      setMsg(`下载任务已创建：${res.job_id.slice(0, 8)}…`)
    } catch (e) {
      if (e instanceof ApiClientError) setMsg(`[${e.code}] ${e.message}`)
      else setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function onPickZip(file: File | null) {
    if (!file) return
    setBusy(true)
    setMsg(null)
    setError(null)
    try {
      const res = await importModelsZip(file)
      setMsg(res.detail || `已导入 ${res.count} 个文件`)
      await reload()
    } catch (e) {
      if (e instanceof ApiClientError) setMsg(`[${e.code}] ${e.message}`)
      else setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  return (
    <div id="models" className="model-center">
      <h3 style={{ marginTop: 0 }}>模型中心</h3>
      <p style={{ fontSize: 13, color: 'var(--text-muted)', marginTop: 0 }}>
        检测 Comfy 已装模型；下载需配置 models 目录。权重需自行准备（许可自负）。
      </p>

      <div className="field">
        <label>Comfy models 目录（comfy_models_root）</label>
        <input
          value={modelsRoot}
          placeholder="例如 <COMFY_MODELS_DIR>"
          onChange={(e) => setModelsRoot(e.target.value)}
        />
      </div>
      <div className="field">
        <label>ModelScope / 镜像源</label>
        <input value={endpoint} onChange={(e) => setEndpoint(e.target.value)} />
      </div>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
        <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void savePaths()}>
          保存路径
        </button>
        <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void reload()}>
          重新检测
        </button>
        <button
          type="button"
          className="btn btn-secondary"
          disabled={busy}
          onClick={() => fileRef.current?.click()}
        >
          导入离线包 (zip)
        </button>
        <input
          ref={fileRef}
          type="file"
          accept=".zip"
          style={{ display: 'none' }}
          onChange={(e) => void onPickZip(e.target.files?.[0] ?? null)}
        />
      </div>

      {msg && (
        <p className="pill" style={{ display: 'inline-block', marginBottom: 12 }}>
          {msg}
        </p>
      )}
      {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

      {inv && (
        <>
          <p style={{ fontSize: 12, color: 'var(--text-faint)' }}>
            Comfy：{inv.comfy_ok ? '可达' : `不可达 · ${inv.comfy_detail}`} · 缺件{' '}
            {inv.gaps.missing_count} ·{' '}
            {inv.gaps.has_any_checkpoint ? '已有 checkpoint' : '未见 checkpoint'}
          </p>
          <div className="table-wrap" style={{ overflowX: 'auto' }}>
            <table className="data-table" style={{ width: '100%', fontSize: 13 }}>
              <thead>
                <tr>
                  <th>状态</th>
                  <th>名称</th>
                  <th>用途</th>
                  <th>放置路径</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {inv.recommended.map((r) => (
                  <tr key={r.id}>
                    <td>
                      <span className={`pill ${r.installed ? 'pill-ok' : 'pill-run'}`}>
                        {r.installed ? '已装' : '缺'}
                      </span>
                    </td>
                    <td>
                      {r.label}
                      <div style={{ fontSize: 11, color: 'var(--text-faint)' }}>{r.size_hint}</div>
                    </td>
                    <td>{r.purpose}</td>
                    <td style={{ fontSize: 11 }} title={r.manual_hint}>
                      {r.hint_path}
                      {r.match ? ` · ${r.match}` : ''}
                    </td>
                    <td>
                      {!r.installed && (
                        <button
                          type="button"
                          className="btn btn-ghost"
                          style={{ fontSize: 12 }}
                          disabled={busy}
                          onClick={() => void onDownload(r.id)}
                        >
                          获取
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
