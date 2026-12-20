import { useCallback, useEffect, useMemo, useState, type CSSProperties } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import { assetFileUrl } from '../api/jobs'
import {
  createProject,
  deleteProject,
  listProjects,
  setActiveProjectId,
  type ProjectItem,
} from '../api/projects'
import { M6_ALIGN } from '../align-m6'

void M6_ALIGN

type Mode = 'list' | 'new'
type ViewMode = 'table' | 'cards'

type ColKey = 'index' | 'name' | 'updated' | 'versions' | 'status' | 'path'

const COLS_KEY = 'xfai_proj_cols'
const PAGE_SIZE = 50

const DEFAULT_COLS: Record<ColKey, boolean> = {
  index: true,
  name: true,
  updated: true,
  versions: true,
  status: true,
  path: false,
}

function loadCols(): Record<ColKey, boolean> {
  try {
    const raw = localStorage.getItem(COLS_KEY)
    if (!raw) return { ...DEFAULT_COLS }
    return { ...DEFAULT_COLS, ...(JSON.parse(raw) as Record<ColKey, boolean>) }
  } catch {
    return { ...DEFAULT_COLS }
  }
}

function saveCols(cols: Record<ColKey, boolean>) {
  localStorage.setItem(COLS_KEY, JSON.stringify(cols))
}

function formatWhen(iso: string): string {
  try {
    const d = new Date(iso)
    const now = new Date()
    const sameDay =
      d.getFullYear() === now.getFullYear() &&
      d.getMonth() === now.getMonth() &&
      d.getDate() === now.getDate()
    if (sameDay) {
      return `今天 ${d.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}`
    }
    const yesterday = new Date(now)
    yesterday.setDate(now.getDate() - 1)
    if (
      d.getFullYear() === yesterday.getFullYear() &&
      d.getMonth() === yesterday.getMonth() &&
      d.getDate() === yesterday.getDate()
    ) {
      return '昨天'
    }
    return d.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
  } catch {
    return iso
  }
}

function statusPill(status?: string) {
  if (status === 'empty') return <span className="pill pill-wait">空项目</span>
  return <span className="pill pill-ok">就绪</span>
}

function thumbStyle(id: string): CSSProperties {
  let h = 0
  for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) >>> 0
  const hue = h % 360
  return { background: `linear-gradient(145deg, hsl(${hue} 25% 62%), hsl(${(hue + 40) % 360} 30% 32%))` }
}

/**
 * 项目库 · mocks 07 / 07b / 07c / 11 补全
 */
export function ProjectsPage() {
  const { ok, label } = useConnectionStatus()
  const navigate = useNavigate()
  const [mode, setMode] = useState<Mode>('list')
  const [view, setView] = useState<ViewMode>('table')
  const [items, setItems] = useState<ProjectItem[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [q, setQ] = useState('')
  const [advName, setAdvName] = useState('')
  const [advStatus, setAdvStatus] = useState<'all' | 'ready' | 'empty'>('all')
  const [advWhen, setAdvWhen] = useState<'all' | 'today' | '7d'>('all')
  const [filters, setFilters] = useState<{
    q: string
    status: 'all' | 'ready' | 'empty'
    when: 'all' | 'today' | '7d'
  }>({ q: '', status: 'all', when: 'all' })
  const [sort, setSort] = useState<'name' | 'updated_at'>('updated_at')
  const [order, setOrder] = useState<'asc' | 'desc'>('desc')
  const [cols, setCols] = useState(loadCols)
  const [showAdv, setShowAdv] = useState(true)
  const [showCols, setShowCols] = useState(true)
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [name, setName] = useState('')
  const [nameErr, setNameErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  const reload = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await listProjects({
        q: filters.q || undefined,
        page,
        page_size: PAGE_SIZE,
        sort,
        order,
        updated_within: filters.when,
        status: filters.status,
      })
      setItems(res.items)
      setTotal(res.total)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }, [filters, page, sort, order])

  useEffect(() => {
    void reload()
  }, [reload])

  const allSelected = items.length > 0 && items.every((i) => selected.has(i.id))

  function toggleAll() {
    if (allSelected) setSelected(new Set())
    else setSelected(new Set(items.map((i) => i.id)))
  }

  function toggleOne(id: string) {
    setSelected((prev) => {
      const n = new Set(prev)
      if (n.has(id)) n.delete(id)
      else n.add(id)
      return n
    })
  }

  function applyFilters() {
    setPage(1)
    setFilters({
      q: advName.trim() || q.trim(),
      status: advStatus,
      when: advWhen,
    })
  }

  function toggleSort(col: 'name' | 'updated_at') {
    if (sort === col) setOrder((o) => (o === 'asc' ? 'desc' : 'asc'))
    else {
      setSort(col)
      setOrder('asc')
    }
    setPage(1)
  }

  function sortMark(col: 'name' | 'updated_at') {
    if (sort !== col) return ' ↕'
    return order === 'asc' ? ' ↑' : ' ↓'
  }

  async function onOpen(p: ProjectItem) {
    setActiveProjectId(p.id)
    navigate('/studio')
  }

  async function onCreate() {
    const n = name.trim()
    if (!n) {
      setNameErr('名称不能为空')
      return
    }
    setBusy(true)
    setNameErr(null)
    try {
      const res = await createProject(n)
      setActiveProjectId(res.project.id)
      navigate('/studio')
    } catch (e) {
      setNameErr(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  async function onBatchDelete() {
    if (selected.size === 0) return
    setBusy(true)
    setError(null)
    try {
      for (const id of selected) {
        await deleteProject(id)
      }
      setSelected(new Set())
      await reload()
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy(false)
    }
  }

  function setCol(key: ColKey, on: boolean) {
    if (key === 'index') return
    const next = { ...cols, [key]: on }
    setCols(next)
    saveCols(next)
  }

  const empty = !loading && items.length === 0 && !filters.q && filters.status === 'all' && filters.when === 'all'

  const right = useMemo(
    () => (
      <button type="button" className="btn btn-primary" onClick={() => setMode('new')}>
        新建项目
      </button>
    ),
    [],
  )

  if (mode === 'new') {
    return (
      <AppShell connectionOk={ok} connectionLabel={label} showSearch={false} rightExtra={null}>
        <div className="page" style={{ maxWidth: 520 }}>
          <div style={{ marginBottom: 12 }}>
            <button type="button" className="btn btn-ghost" onClick={() => setMode('list')}>
              ← 返回项目库
            </button>
          </div>
          <h1 className="page-title">新建项目</h1>
          <p className="page-desc">整页表单 · 创建后打开创作台（会话按项目隔离）</p>
          <div className="panel">
            <div className={`field${nameErr ? ' field-error' : ''}`}>
              <label htmlFor="proj-name">项目名称</label>
              <input
                id="proj-name"
                placeholder="例如：霓虹雨巷 KV"
                value={name}
                onChange={(e) => {
                  setName(e.target.value)
                  setNameErr(null)
                }}
              />
              {nameErr && <span className="form-error">{nameErr}</span>}
            </div>
            <div className="field">
              <label>存放位置</label>
              <select disabled>
                <option>库根内新建文件夹（推荐）</option>
              </select>
            </div>
            <div className="field">
              <label>默认场景预设</label>
              <select defaultValue="概念原画">
                <option>概念原画</option>
                <option>写实摄影</option>
                <option>海报底图</option>
              </select>
            </div>
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <button type="button" className="btn btn-primary" disabled={busy} onClick={() => void onCreate()}>
                创建并打开创作台
              </button>
              <button type="button" className="btn btn-ghost" onClick={() => setMode('list')}>
                取消
              </button>
            </div>
          </div>
        </div>
      </AppShell>
    )
  }

  return (
    <AppShell connectionOk={ok} connectionLabel={label} showSearch={false} rightExtra={right}>
      <div className="page">
        <h1 className="page-title">项目库{view === 'cards' ? ' · 卡片' : ''}</h1>
        <p className="page-desc">搜索 / 高级搜索 / 表卡 / 列设置 / 批删 / 分页</p>

        <div className="toolbar" style={{ marginBottom: 12 }}>
          <input
            className="search"
            style={{ maxWidth: 280 }}
            placeholder="搜索项目…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                setAdvName(q.trim())
                applyFilters()
              }
            }}
            aria-label="搜索项目"
          />
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setAdvName(q.trim())
              applyFilters()
            }}
          >
            搜索
          </button>
          <button type="button" className="btn btn-ghost" onClick={() => setShowAdv((v) => !v)}>
            {showAdv ? '收起高级' : '高级搜索'}
          </button>
          <button type="button" className="btn btn-ghost" onClick={() => setShowCols((v) => !v)}>
            {showCols ? '收起列设置' : '列设置'}
          </button>
        </div>

        {showAdv && (
          <div className="proj-drawer">
            <h3>高级搜索</h3>
            <div className="proj-adv">
              <div className="field" style={{ margin: 0 }}>
                <label htmlFor="adv-name">名称包含</label>
                <input
                  id="adv-name"
                  placeholder="关键词"
                  value={advName}
                  onChange={(e) => setAdvName(e.target.value)}
                />
              </div>
              <div className="field" style={{ margin: 0 }}>
                <label htmlFor="adv-status">状态</label>
                <select
                  id="adv-status"
                  value={advStatus}
                  onChange={(e) => setAdvStatus(e.target.value as typeof advStatus)}
                >
                  <option value="all">全部</option>
                  <option value="ready">就绪（有版本）</option>
                  <option value="empty">空项目</option>
                </select>
              </div>
              <div className="field" style={{ margin: 0 }}>
                <label htmlFor="adv-when">更新时间</label>
                <select
                  id="adv-when"
                  value={advWhen}
                  onChange={(e) => setAdvWhen(e.target.value as typeof advWhen)}
                >
                  <option value="all">不限</option>
                  <option value="today">今天</option>
                  <option value="7d">近 7 天</option>
                </select>
              </div>
              <button type="button" className="btn btn-primary" onClick={applyFilters}>
                应用
              </button>
            </div>
          </div>
        )}

        {showCols && view === 'table' && (
          <div className="proj-drawer">
            <h3>列设置</h3>
            <div className="proj-cols">
              <label>
                <input type="checkbox" checked disabled /> # 序号
              </label>
              <label>
                <input type="checkbox" checked={cols.name} onChange={(e) => setCol('name', e.target.checked)} /> 名称
              </label>
              <label>
                <input type="checkbox" checked={cols.updated} onChange={(e) => setCol('updated', e.target.checked)} />{' '}
                更新
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={cols.versions}
                  onChange={(e) => setCol('versions', e.target.checked)}
                />{' '}
                版本数
              </label>
              <label>
                <input type="checkbox" checked={cols.status} onChange={(e) => setCol('status', e.target.checked)} />{' '}
                状态
              </label>
              <label>
                <input type="checkbox" checked={cols.path} onChange={(e) => setCol('path', e.target.checked)} /> 路径
              </label>
            </div>
          </div>
        )}

        <div className="toolbar" style={{ marginBottom: 16 }}>
          <div className="seg">
            <button type="button" aria-pressed={view === 'table'} onClick={() => setView('table')}>
              表
            </button>
            <button type="button" aria-pressed={view === 'cards'} onClick={() => setView('cards')}>
              卡
            </button>
          </div>
          {view === 'table' && (
            <button type="button" className="btn btn-ghost" onClick={() => setCols({ ...DEFAULT_COLS })}>
              列宽重置
            </button>
          )}
          <div style={{ flex: 1 }} />
          {selected.size > 0 && (
            <button type="button" className="btn btn-danger" disabled={busy} onClick={() => void onBatchDelete()}>
              批量删除（已选 {selected.size}）
            </button>
          )}
        </div>

        {error && <p className="form-error">{error}</p>}

        {loading && (
          <div className="panel state-block">
            <h3>加载中</h3>
            <p>正在读取项目列表…</p>
          </div>
        )}

        {empty && (
          <div className="panel state-block" style={{ textAlign: 'center', padding: '56px 24px' }}>
            <p style={{ margin: '0 0 8px', fontFamily: 'var(--font-ui)', fontSize: 16, fontWeight: 600 }}>
              还没有项目
            </p>
            <p style={{ margin: '0 0 16px', color: 'var(--text-muted)', fontSize: 13 }}>
              创建第一个项目后，即可在创作台出图与改图。
            </p>
            <button type="button" className="btn btn-primary" onClick={() => setMode('new')}>
              新建项目
            </button>
            <Link className="btn btn-secondary" to="/onboarding" style={{ marginLeft: 8 }}>
              先做引擎引导
            </Link>
          </div>
        )}

        {!loading && !empty && view === 'table' && (
          <>
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr>
                    <th>
                      <input type="checkbox" checked={allSelected} onChange={toggleAll} aria-label="全选" />
                    </th>
                    {cols.index && <th className="num">#</th>}
                    {cols.name && (
                      <th>
                        <button type="button" className="th-sort" onClick={() => toggleSort('name')}>
                          名称{sortMark('name')}
                        </button>
                      </th>
                    )}
                    {cols.updated && (
                      <th>
                        <button type="button" className="th-sort" onClick={() => toggleSort('updated_at')}>
                          更新{sortMark('updated_at')}
                        </button>
                      </th>
                    )}
                    {cols.versions && <th>版本</th>}
                    {cols.status && <th>状态</th>}
                    {cols.path && <th>路径</th>}
                  </tr>
                </thead>
                <tbody>
                  {items.map((p, idx) => (
                    <tr key={p.id}>
                      <td>
                        <input
                          type="checkbox"
                          checked={selected.has(p.id)}
                          onChange={() => toggleOne(p.id)}
                          aria-label={`选择 ${p.name}`}
                        />
                      </td>
                      {cols.index && <td className="num">{(page - 1) * PAGE_SIZE + idx + 1}</td>}
                      {cols.name && (
                        <td>
                          <button type="button" className="linkish" onClick={() => void onOpen(p)}>
                            {p.name}
                          </button>
                        </td>
                      )}
                      {cols.updated && <td>{formatWhen(p.updated_at || p.created_at)}</td>}
                      {cols.versions && <td>{p.version_count ?? 0}</td>}
                      {cols.status && <td>{statusPill(p.status)}</td>}
                      {cols.path && (
                        <td style={{ fontSize: 12, color: 'var(--text-muted)', maxWidth: 220 }}>{p.root_path}</td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}

        {!loading && !empty && view === 'cards' && (
          <div className="proj-cards">
            {items.map((p) => (
              <div key={p.id} className={`proj-card-wrap${selected.has(p.id) ? ' selected' : ''}`}>
                <input
                  type="checkbox"
                  className="proj-card-check"
                  checked={selected.has(p.id)}
                  onChange={() => toggleOne(p.id)}
                  aria-label={`选择 ${p.name}`}
                />
                <button
                  type="button"
                  className={`proj-card${selected.has(p.id) ? ' selected' : ''}`}
                  onClick={() => void onOpen(p)}
                >
                  <div
                    className="thumb"
                    style={
                      p.cover_asset_id
                        ? { backgroundImage: `url(${assetFileUrl(p.cover_asset_id)})` }
                        : thumbStyle(p.id)
                    }
                  />
                  <div className="body">
                    <strong>{p.name}</strong>
                    {formatWhen(p.updated_at || p.created_at)} · {p.version_count ?? 0} 版本
                    <br />
                    {statusPill(p.status)}
                  </div>
                </button>
              </div>
            ))}
          </div>
        )}

        {!loading && items.length === 0 && !empty && (
          <div className="panel state-block">
            <h3>无匹配项目</h3>
            <p>换个关键词或放宽筛选条件。</p>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setQ('')
                setAdvName('')
                setAdvStatus('all')
                setAdvWhen('all')
                setPage(1)
                setFilters({ q: '', status: 'all', when: 'all' })
              }}
            >
              清空筛选
            </button>
          </div>
        )}

        {!loading && !empty && (
          <div className="toolbar" style={{ justifyContent: 'flex-end', marginTop: 12 }}>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              上一页
            </button>
            <span style={{ fontSize: 12, color: 'var(--text-muted)', margin: '0 8px' }}>
              每页 {PAGE_SIZE} · {page} / {totalPages} · 共 {total}
            </span>
            <button
              type="button"
              className="btn btn-ghost"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              下一页
            </button>
          </div>
        )}
      </div>
    </AppShell>
  )
}
