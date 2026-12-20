import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import {
  assetFileUrl,
  ensureDefaultProject,
  listVersions,
  setCurrentAsset,
  type VersionItem,
} from '../api/jobs'
import { M3_ALIGN } from '../align-m3'

void M3_ALIGN

/**
 * 版本轨 · 对齐 mock 03-versions.html
 */
export function VersionsPage() {
  const { ok, label } = useConnectionStatus()
  const [params] = useSearchParams()
  const [sessionId, setSessionId] = useState(params.get('session') || '')
  const [items, setItems] = useState<VersionItem[]>([])
  const [view, setView] = useState<'timeline' | 'table'>('timeline')
  const [filter, setFilter] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  const reload = useCallback(async (sid: string) => {
    if (!sid) return
    const res = await listVersions(sid)
    setItems(res.items)
  }, [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        await ensureDefaultProject()
        const sid = params.get('session') || sessionStorage.getItem('xfai_session_id') || ''
        if (cancelled) return
        setSessionId(sid)
        if (sid) await reload(sid)
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e))
      }
    })()
    return () => {
      cancelled = true
    }
  }, [params, reload])

  async function onSetCurrent(v: VersionItem) {
    if (!sessionId || !v.can_set_current) return
    setBusyId(v.asset.id)
    setError(null)
    try {
      await setCurrentAsset(sessionId, v.asset.id)
      await reload(sessionId)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusyId(null)
    }
  }

  const filtered = items.filter((v) => {
    if (!filter.trim()) return true
    const q = filter.trim().toLowerCase()
    return (
      String(v.seed ?? '').includes(q) ||
      (v.prompt || '').toLowerCase().includes(q) ||
      v.label.toLowerCase().includes(q)
    )
  })

  return (
    <AppShell connectionOk={ok} connectionLabel={label}>
      <div className="page">
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8 }}>
          <h1 className="page-title" style={{ margin: 0 }}>
            版本轨
          </h1>
          <div style={{ flex: 1 }} />
          <Link className="btn btn-ghost" to={sessionId ? `/studio?session=${sessionId}` : '/studio'}>
            ← 回创作
          </Link>
        </div>
        <p className="page-desc">横向时间线浏览 · 设为主图后回创作台继续改</p>

        {!sessionId && (
          <p style={{ color: 'var(--danger)' }}>
            未绑定会话。请从创作台进入，或刷新后自动使用最近会话。
          </p>
        )}
        {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

        <div className="toolbar" style={{ display: 'flex', gap: 12, marginBottom: 16, flexWrap: 'wrap' }}>
          <input
            placeholder="种子 / 提示词"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            style={{
              padding: '8px 12px',
              border: '1px solid var(--border)',
              borderRadius: 4,
              minWidth: 200,
            }}
          />
          <div className="seg">
            <button type="button" aria-pressed={view === 'timeline'} onClick={() => setView('timeline')}>
              时间线
            </button>
            <button type="button" aria-pressed={view === 'table'} onClick={() => setView('table')}>
              表格
            </button>
          </div>
        </div>

        {view === 'timeline' && (
          <div className="timeline">
            {filtered.map((v) => (
              <div key={v.asset.id} className={`node${v.is_current ? ' cur' : ''}`}>
                <div className="t">
                  <img src={assetFileUrl(v.asset.id)} alt={v.label} />
                </div>
                <div className="m">
                  <strong>
                    {v.label}
                    {v.is_current ? ' · 当前' : ''}
                  </strong>
                  <br />
                  {v.seed ?? '—'}
                  <br />
                  <span style={{ color: 'var(--text-faint)' }}>{v.job_type}</span>
                  {v.is_current ? (
                    <button type="button" className="btn btn-primary" style={{ marginTop: 8, width: '100%' }} disabled>
                      已是主图
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ marginTop: 8, width: '100%' }}
                      disabled={!v.can_set_current || busyId === v.asset.id}
                      onClick={() => void onSetCurrent(v)}
                    >
                      {v.can_set_current ? '设为主图' : '不可设（失败）'}
                    </button>
                  )}
                </div>
              </div>
            ))}
            {filtered.length === 0 && <p style={{ color: 'var(--text-muted)' }}>暂无版本 · 请先在创作台生成</p>}
          </div>
        )}

        {view === 'table' && (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th className="num">#</th>
                  <th>版本</th>
                  <th>种子</th>
                  <th>类型</th>
                  <th>提示词</th>
                  <th>工作流</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {[...filtered].reverse().map((v) => (
                  <tr key={v.asset.id}>
                    <td className="num">{v.index + 1}</td>
                    <td>
                      {v.label}
                      {v.is_current ? ' 当前' : ''}
                    </td>
                    <td>{v.seed ?? '—'}</td>
                    <td>{v.job_type}</td>
                    <td style={{ maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                      {v.prompt || '—'}
                    </td>
                    <td>{v.workflow_id || '—'}</td>
                    <td>
                      {v.is_current ? (
                        <button type="button" className="btn btn-ghost" disabled>
                          当前
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="btn btn-secondary"
                          disabled={!v.can_set_current}
                          onClick={() => void onSetCurrent(v)}
                        >
                          设为主图
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <p style={{ fontSize: 12, color: 'var(--text-faint)', marginTop: 12 }}>
          失败任务不出现在「可设为主图」列表（TR-CHAT）。仅成功落盘资产可回退。
        </p>
      </div>
    </AppShell>
  )
}
