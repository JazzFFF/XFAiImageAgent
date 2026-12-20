import { useEffect, useState } from 'react'
import { cancelAllActive, listJobs } from '../../api/jobs'
import { useToast } from './ToastHost'

type Props = {
  open: boolean
  onDismiss: () => void
  onWaitAndHide: () => void
  onAbortAndExit: () => void
}

/**
 * 对齐 mock 08-overlays · 任务未结束退出确认
 */
export function ExitConfirmModal({ open, onDismiss, onWaitAndHide, onAbortAndExit }: Props) {
  const [busy, setBusy] = useState(false)
  const toast = useToast()

  if (!open) return null

  return (
    <div className="xf-backdrop" role="presentation">
      <div className="xf-modal" role="dialog" aria-labelledby="exit-title">
        <h2 id="exit-title" style={{ margin: '0 0 8px', fontFamily: 'var(--font-ui)', fontSize: 18 }}>
          任务尚未结束
        </h2>
        <p style={{ margin: '0 0 20px', color: 'var(--text-muted)', fontSize: 14 }}>
          退出前选择：等待完成（进托盘续跑）、中止后退出，或取消。
        </p>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          <button type="button" className="btn btn-primary" disabled={busy} onClick={onWaitAndHide}>
            等完再退出
          </button>
          <button
            type="button"
            className="btn btn-danger"
            disabled={busy}
            onClick={() => {
              setBusy(true)
              void (async () => {
                try {
                  const r = await cancelAllActive()
                  toast.push(`已中止 ${r.count} 个任务 · 主资产未假成功`)
                  onAbortAndExit()
                } finally {
                  setBusy(false)
                }
              })()
            }}
          >
            中止并退出
          </button>
          <button type="button" className="btn btn-ghost" disabled={busy} onClick={onDismiss}>
            取消
          </button>
        </div>
      </div>
    </div>
  )
}

export function useActiveJobCount(pollMs = 2000) {
  const [count, setCount] = useState(0)
  useEffect(() => {
    let alive = true
    const tick = async () => {
      try {
        const res = await listJobs(50)
        if (!alive) return
        setCount(res.items.filter((j) => j.status === 'pending' || j.status === 'running').length)
      } catch {
        /* ignore */
      }
    }
    void tick()
    const id = window.setInterval(() => void tick(), pollMs)
    return () => {
      alive = false
      window.clearInterval(id)
    }
  }, [pollMs])
  return count
}
