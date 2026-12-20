import { NavLink, Link } from 'react-router-dom'
import type { ReactNode } from 'react'

const TABS = [
  { to: '/projects', label: '项目' },
  { to: '/studio', label: '创作' },
  { to: '/queue', label: '队列' },
  { to: '/versions', label: '版本' },
  { to: '/export', label: '交付' },
  { to: '/settings', label: '设置' },
] as const

type Props = {
  children: ReactNode
  connectionOk?: boolean | null
  connectionLabel?: string
  showSearch?: boolean
  rightExtra?: ReactNode
}

export function AppShell({
  children,
  connectionOk = null,
  connectionLabel,
  showSearch = true,
  rightExtra,
}: Props) {
  const pill =
    connectionOk === true ? (
      <span className="pill pill-ok">{connectionLabel ?? '本机已连接'}</span>
    ) : connectionOk === false ? (
      <span className="pill pill-fail">{connectionLabel ?? 'Comfy 未测通'}</span>
    ) : (
      <span className="pill">{connectionLabel ?? '状态未知'}</span>
    )

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand-mark">
          <span className="mark">XF</span> Image Agent
        </div>
        {showSearch && (
          <input className="search" placeholder="搜索项目 / 版本 / 任务…" aria-label="搜索" />
        )}
        <div className="right">
          {pill}
          {rightExtra}
          <Link className="btn btn-secondary" to="/settings">
            连接
          </Link>
          <Link className="btn btn-primary" to="/export">
            导出
          </Link>
        </div>
      </header>
      <nav className="modetabs" aria-label="模式">
        {TABS.map((t) => (
          <NavLink key={t.to} to={t.to} className="tab-link">
            {t.label}
          </NavLink>
        ))}
      </nav>
      <div className="page-shell">{children}</div>
    </div>
  )
}
