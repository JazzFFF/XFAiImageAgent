import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import { cancelJob, listJobs, type Job } from '../api/jobs'
import { useToast } from '../features/overlays/ToastHost'
import { M4_ALIGN } from '../align-m4'
import { ApiClientError } from '../api/errors'

void M4_ALIGN

function statusPill(job: Job) {
  switch (job.status) {
    case 'running':
      return <span className="pill pill-run">{job.progress?.percent ?? 0}%</span>
    case 'pending':
      return <span className="pill pill-wait">排队</span>
    case 'success':
      return <span className="pill pill-ok">成功</span>
    case 'cancelled':
      return <span className="pill pill-fail">已取消</span>
    case 'failed':
    case 'interrupted':
      return <span className="pill pill-fail">{job.error_code || '失败'}</span>
    default:
      return <span className="pill">{job.status}</span>
  }
}

function summary(job: Job): string {
  const p = (job.params?.prompt as string) || ''
  return p.length > 40 ? `${p.slice(0, 40)}…` : p || job.workflow_id || '—'
}

/**
 * 任务队列 · 对齐 mock 02 / 02b
 */
export function QueuePage() {
  const { ok, label } = useConnectionStatus()
  const toast = useToast()
  const [items, setItems] = useState<Job[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busyId, setBusyId] = useState<string | null>(null)

  const reload = useCallback(async () => {
    const res = await listJobs(80)
    setItems(res.items)
  }, [])

  useEffect(() => {
    let alive = true
    const tick = async () => {
      try {
        if (!alive) return
        await reload()
      } catch (e) {
        if (alive) setError(e instanceof Error ? e.message : String(e))
      }
    }
    void tick()
    const id = window.setInterval(() => void tick(), 1500)
    return () => {
      alive = false
      window.clearInterval(id)
    }
  }, [reload])

  const active = items.find((j) => j.status === 'running')
  const pending = items.filter((j) => j.status === 'pending')
  const idle = !active && pending.length === 0

  async function onCancel(jobId: string, labelText: string) {
    setBusyId(jobId)
    setError(null)
    try {
      const res = await cancelJob(jobId)
      toast.push(res.note || `已取消 ${labelText} · 主资产未变更`)
      await reload()
    } catch (e) {
      const msg =
        e instanceof ApiClientError ? `[${e.code}] ${e.message}` : e instanceof Error ? e.message : String(e)
      setError(msg)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <AppShell
      connectionOk={ok}
      connectionLabel={label}
      rightExtra={
        active ? <span className="pill pill-run">执行中</span> : idle ? null : <span className="pill pill-wait">排队中</span>
      }
    >
      <div className="page">
        <h1 className="page-title">任务队列</h1>
        <p className="page-desc">
          {idle ? '空闲态' : '单执行闸门 · 预排队可视化 · 取消不假成功'}
        </p>
        {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

        {idle ? (
          <div className="panel" style={{ textAlign: 'center', padding: '48px 24px' }}>
            <p style={{ margin: '0 0 8px', fontFamily: 'var(--font-ui)', fontSize: 16, fontWeight: 600 }}>
              队列空闲
            </p>
            <p style={{ margin: '0 0 16px', color: 'var(--text-muted)', fontSize: 13 }}>
              没有执行或排队中的任务。关窗进托盘时，有任务才会在此续跑。
            </p>
            <Link className="btn btn-primary" to="/studio">
              去创作台生成
            </Link>
          </div>
        ) : (
          <>
            {active && (
              <div className="panel" style={{ marginBottom: 16 }}>
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    marginBottom: 10,
                  }}
                >
                  <strong style={{ fontFamily: 'var(--font-ui)' }}>
                    {active.id.slice(0, 8)} · {active.type}
                  </strong>
                  <span className="pill pill-run">{active.progress?.percent ?? 0}%</span>
                </div>
                <p style={{ margin: '0 0 10px', color: 'var(--text-muted)', fontSize: 13 }}>
                  {summary(active)}
                  {active.progress?.detail ? ` · ${active.progress.detail}` : ''}
                </p>
                <div className="progress">
                  <span style={{ width: `${Math.min(100, active.progress?.percent ?? 1)}%` }} />
                </div>
                <div style={{ marginTop: 14 }}>
                  <button
                    type="button"
                    className="btn btn-danger"
                    disabled={busyId === active.id}
                    onClick={() => void onCancel(active.id, active.id.slice(0, 8))}
                  >
                    取消当前
                  </button>
                </div>
              </div>
            )}

            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr>
                    <th className="num">#</th>
                    <th>类型</th>
                    <th>摘要</th>
                    <th>状态</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((j, idx) => (
                    <tr key={j.id}>
                      <td className="num">{idx + 1}</td>
                      <td>{j.type}</td>
                      <td>{summary(j)}</td>
                      <td>{statusPill(j)}</td>
                      <td>
                        {j.status === 'pending' && (
                          <button
                            type="button"
                            className="btn btn-ghost"
                            disabled={busyId === j.id}
                            onClick={() => void onCancel(j.id, j.id.slice(0, 8))}
                          >
                            移出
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
    </AppShell>
  )
}
