import { Link } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import { M6_ALIGN } from '../align-m6'

void M6_ALIGN

/**
 * 空 / 错 / 载 态总检 · mock 09-states.html（标本页）
 */
export function StatesPage() {
  const { ok, label } = useConnectionStatus()
  return (
    <AppShell connectionOk={ok} connectionLabel={label} showSearch={false}>
      <div className="page">
        <h1 className="page-title">空 / 错 / 载</h1>
        <p className="page-desc">关键屏态标本 · CAP-UI-06 总检（与主台/项目库/队列实际态对照）</p>
        <div className="states-grid">
          <div className="panel state-block">
            <div className="state-icon" aria-hidden />
            <h3>空态</h3>
            <p>还没有内容。从项目库新建或去创作台生成。</p>
            <Link className="btn btn-primary" to="/projects">
              去项目库
            </Link>
          </div>
          <div className="panel state-block">
            <div className="state-icon err" aria-hidden />
            <h3>错误态</h3>
            <p>示例：无法连接编排服务。请确认 orch :8101 已启动。</p>
            <Link className="btn btn-secondary" to="/health">
              健康检查
            </Link>
          </div>
          <div className="panel state-block">
            <div className="state-icon load" aria-hidden />
            <h3>加载态</h3>
            <p>任务进行中或列表拉取时展示，按钮应禁用并防连点。</p>
            <button type="button" className="btn btn-primary" disabled>
              处理中…
            </button>
          </div>
          <div className="panel state-block">
            <div className="state-icon warn" aria-hidden />
            <h3>未连接</h3>
            <p>Comfy 未测通时生成入口禁用，并指向设置 / 引导。</p>
            <Link className="btn btn-secondary" to="/onboarding">
              首次引导
            </Link>
          </div>
        </div>
      </div>
    </AppShell>
  )
}
