import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import {
  exportEnvInventory,
  fetchHealthReport,
  type HealthCheck,
  type HealthReport,
} from '../api/projects'
import { M6_ALIGN } from '../align-m6'

void M6_ALIGN

function Pill({ status }: { status: string }) {
  if (status === 'ok') return <span className="pill pill-ok">通过</span>
  if (status === 'warn') return <span className="pill pill-wait">警告</span>
  return <span className="pill pill-fail">失败</span>
}

/**
 * 健康检查 · mock 12-health.html
 */
export function HealthPage() {
  const { ok, label } = useConnectionStatus()
  const [report, setReport] = useState<HealthReport | null>(null)
  const [busy, setBusy] = useState(false)
  const [exportPath, setExportPath] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const reload = useCallback(async () => {
    setBusy(true)
    setError(null)
    try {
      const r = await fetchHealthReport()
      setReport(r)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }, [])

  useEffect(() => {
    void reload()
  }, [reload])

  async function onExport() {
    setBusy(true)
    setError(null)
    try {
      const r = await exportEnvInventory()
      setExportPath(r.path)
      await reload()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  const checks: HealthCheck[] = report?.checks ?? []

  return (
    <AppShell connectionOk={ok} connectionLabel={label} showSearch={false}>
      <div className="page" style={{ maxWidth: 640 }}>
        <h1 className="page-title">健康检查</h1>
        <p className="page-desc">TR-PRIV · 一键探测 Comfy / 磁盘 / GPU（若可得）</p>
        <div style={{ marginBottom: 16, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void reload()}>
            {busy ? '检查中…' : '重新检查'}
          </button>
          <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => void onExport()}>
            导出环境清单
          </button>
          <Link className="btn btn-ghost" to="/settings">
            ← 设置
          </Link>
          <Link className="btn btn-ghost" to="/about">
            关于
          </Link>
        </div>
        {error && <p className="form-error">{error}</p>}
        {exportPath && (
          <p className="page-desc" style={{ marginBottom: 12 }}>
            清单已写入：<code>{exportPath}</code>
          </p>
        )}
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th>检查项</th>
                <th>结果</th>
                <th>详情</th>
              </tr>
            </thead>
            <tbody>
              {checks.length === 0 && (
                <tr>
                  <td colSpan={3}>{busy ? '加载中…' : '暂无结果'}</td>
                </tr>
              )}
              {checks.map((c) => (
                <tr key={c.id}>
                  <td>{c.label}</td>
                  <td>
                    <Pill status={c.status} />
                  </td>
                  <td>{c.detail}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {report?.checked_at && (
          <p className="page-desc" style={{ marginTop: 12 }}>
            上次检查 {report.checked_at} · orch {report.version}
          </p>
        )}
      </div>
    </AppShell>
  )
}
