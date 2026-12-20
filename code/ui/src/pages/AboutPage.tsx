import { Link } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import { M6_ALIGN } from '../align-m6'

void M6_ALIGN

const APP_VERSION = '0.6.0'

/**
 * 关于 · mock 13-about.html
 */
export function AboutPage() {
  const { ok, label } = useConnectionStatus()
  return (
    <AppShell connectionOk={ok} connectionLabel={label} showSearch={false}>
      <div className="page" style={{ maxWidth: 560 }}>
        <h1 className="page-title">关于</h1>
        <p className="page-desc">版本信息 · 私有化声明 · 咨询信息（Wave2 占位）</p>
        <div className="panel" style={{ marginBottom: 16 }}>
          <p style={{ margin: '0 0 8px', fontFamily: 'var(--font-ui)', fontSize: 16, fontWeight: 600 }}>
            XFAi Image Agent
          </p>
          <p style={{ margin: 0, color: 'var(--text-muted)', fontSize: 13 }}>
            版本 {APP_VERSION} · 视觉方案2 日光制版台
            <br />
            生成主路径默认本机 Comfy，不出公网云出图。
          </p>
        </div>
        <div className="panel">
          <h3 style={{ margin: '0 0 8px', fontFamily: 'var(--font-ui)', fontSize: 13 }}>咨询信息（Wave2）</h3>
          <p style={{ margin: 0, fontSize: 13, color: 'var(--text-muted)' }}>
            字段可配置，当前为空占位，不展示假联系方式。
          </p>
          <ul style={{ margin: '12px 0 0', paddingLeft: 18, color: 'var(--text-faint)', fontSize: 13 }}>
            <li>QQ —（未配置）</li>
            <li>QQ 群 —（未配置）</li>
            <li>技术站点 —（未配置）</li>
          </ul>
        </div>
        <div style={{ marginTop: 16, display: 'flex', gap: 8 }}>
          <Link className="btn btn-ghost" to="/settings">
            ← 设置
          </Link>
          <Link className="btn btn-secondary" to="/health">
            健康检查
          </Link>
        </div>
      </div>
    </AppShell>
  )
}
