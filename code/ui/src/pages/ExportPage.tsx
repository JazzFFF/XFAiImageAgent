import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { AppShell } from '../layout/AppShell'
import { useConnectionStatus } from '../hooks/useConnectionStatus'
import {
  ensureDefaultProject,
  fetchCmykProfiles,
  getJob,
  getSessionCurrent,
  listExports,
  printPreview,
  submitExport,
  type Asset,
  type ExportRecord,
} from '../api/jobs'
import { fetchSettings, type CmykProfileOption } from '../api/settings'
import { useToast } from '../features/overlays/ToastHost'
import { M5_ALIGN } from '../align-m5'
import { ApiClientError } from '../api/errors'

void M5_ALIGN

type Kind = '4k' | 'print'
type Step = 1 | 2 | 3

/**
 * 交付导出 · 对齐 mock 04 / 04b · 确认后入队真像素导出
 */
export function ExportPage() {
  const { ok, label } = useConnectionStatus()
  const toast = useToast()
  const [step, setStep] = useState<Step>(1)
  const [kind, setKind] = useState<Kind>('4k')
  const [template, setTemplate] = useState('A4_portrait')
  const [customW, setCustomW] = useState(210)
  const [customH, setCustomH] = useState(297)
  const [printSpec, setPrintSpec] = useState<Record<string, number | string> | null>(null)
  const [bleedMm, setBleedMm] = useState(3)
  const [cmykProfile, setCmykProfile] = useState('iso_coated_v2')
  const [cmykProfiles, setCmykProfiles] = useState<CmykProfileOption[]>([])
  const [projectId, setProjectId] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [asset, setAsset] = useState<Asset | null>(null)
  const [history, setHistory] = useState<ExportRecord[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [lastPath, setLastPath] = useState<string | null>(null)

  const reloadHistory = useCallback(async (pid: string) => {
    const res = await listExports(pid)
    setHistory(res.items)
  }, [])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        const pid = await ensureDefaultProject()
        if (cancelled) return
        setProjectId(pid)
        const sid = sessionStorage.getItem('xfai_session_id')
        setSessionId(sid)
        if (sid) {
          const cur = await getSessionCurrent(sid)
          if (!cancelled && cur.asset) setAsset(cur.asset)
        }
        await reloadHistory(pid)
        const settings = await fetchSettings()
        const active = settings.prepress_cmyk_profile || 'iso_coated_v2'
        const profRes = await fetchCmykProfiles(settings.prepress_cmyk_custom_path)
        setCmykProfiles(profRes.profiles)
        const preferred = profRes.profiles.find((p) => p.id === active)
        if (preferred?.available) {
          setCmykProfile(active)
        } else {
          const fallback = profRes.profiles.find((p) => p.available)
          if (fallback) setCmykProfile(fallback.id)
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e))
      }
    })()
    return () => {
      cancelled = true
    }
  }, [reloadHistory])

  useEffect(() => {
    if (kind !== 'print') return
    void (async () => {
      try {
        const res = await printPreview({
          template,
          width_mm: template === 'custom' ? customW : undefined,
          height_mm: template === 'custom' ? customH : undefined,
          bleed_mm: bleedMm,
          cmyk_profile: cmykProfile,
        })
        setPrintSpec(res.spec)
      } catch {
        setPrintSpec(null)
      }
    })()
  }, [kind, template, customW, customH, bleedMm, cmykProfile])

  const activeCmyk = cmykProfiles.find((p) => p.id === cmykProfile)

  const readmePreview = useMemo(() => {
    if (!printSpec) return ''
    return [
      'XFAiImageAgent 印前包 (W1.5)',
      `成品(trim): ${printSpec.width_mm} × ${printSpec.height_mm} mm (${printSpec.template})`,
      `出血: ${printSpec.bleed_mm} mm/边 → ${printSpec.bleed_width_px} × ${printSpec.bleed_height_px} px`,
      `分辨率: ${printSpec.dpi} dpi`,
      `色彩: CMYK · ${printSpec.cmyk_profile_label ?? printSpec.icc_profile} · ${printSpec.output_condition}`,
      `PDF: ${printSpec.pdfx_version} · 含 TrimBox/BleedBox/裁切线`,
      '产出: print.pdf + print_cmyk.tif + print_trim.png(预览)',
      `源资产: ${asset?.id?.slice(0, 8) ?? '—'}…`,
    ].join('\n')
  }, [printSpec, asset])

  async function onConfirmExport() {
    setError(null)
    if (!projectId || !sessionId) {
      setError('缺少项目/会话。请先从创作台生成并保留会话。')
      return
    }
    if (!asset) {
      setError('无主资产。请先在创作台出图。')
      return
    }
    setBusy(true)
    setStep(3)
    try {
      const submitted = await submitExport({
        session_id: sessionId,
        project_id: projectId,
        asset_id: asset.id,
        kind,
        template,
        width_mm: template === 'custom' ? customW : undefined,
        height_mm: template === 'custom' ? customH : undefined,
        bleed_mm: bleedMm,
        cmyk_profile: cmykProfile,
        client_request_id: crypto.randomUUID(),
      })
      // poll until done
      for (let i = 0; i < 120; i++) {
        await new Promise((r) => setTimeout(r, 500))
        const st = await getJob(submitted.job_id)
        if (['success', 'failed', 'cancelled'].includes(st.job.status)) {
          if (st.job.status === 'success') {
            const path = String(st.job.params?.path || '')
            setLastPath(path)
            const w = st.job.params?.width
            const h = st.job.params?.height
            toast.push(
              kind === '4k'
                ? `4K 已落盘 · ${w}×${h}（真像素，非仅 DPI）`
                : `印前包已写入 · CMYK PDF/X + ${w}×${h} trim`,
            )
            await reloadHistory(projectId)
          } else {
            setError(st.job.progress?.detail || st.job.error_code || '导出失败')
          }
          break
        }
      }
    } catch (e) {
      const msg =
        e instanceof ApiClientError ? `[${e.code}] ${e.message}` : e instanceof Error ? e.message : String(e)
      setError(msg)
    } finally {
      setBusy(false)
    }
  }

  async function openFolder() {
    if (!lastPath) {
      toast.push('暂无最近导出路径')
      return
    }
    try {
      await navigator.clipboard.writeText(lastPath)
      toast.push(`路径已复制：${lastPath}`)
    } catch {
      toast.push(`路径：${lastPath}`)
    }
  }

  return (
    <AppShell
      connectionOk={ok}
      connectionLabel={label}
      rightExtra={
        <>
          <Link className="btn btn-ghost" to="/studio">
            ← 创作
          </Link>
        </>
      }
    >
      <div className="page">
        <h1 className="page-title">{kind === 'print' ? '印前导出 (W1.5)' : '交付导出'}</h1>
        <p className="page-desc">
          {kind === 'print'
            ? 'CMYK ICC 转换 · 出血扩展 · PDF/X-1a + 裁切线 · 真印前包（非占位说明）'
            : '分步确认 · 预览不得冒充 4K · 印刷走 W1.5 印前管线'}
        </p>
        {error && <p style={{ color: 'var(--danger)' }}>{error}</p>}

        <div className="steps3">
          <button
            type="button"
            className={`panel${step === 1 ? ' on' : ''}`}
            onClick={() => setStep(1)}
            style={{ textAlign: 'left', cursor: 'pointer', border: '1px solid var(--border)' }}
          >
            <strong style={{ fontFamily: 'var(--font-ui)' }}>1 · 类型</strong>
            <p style={{ margin: '8px 0 0', fontSize: 13, color: 'var(--text-muted)' }}>
              {kind === '4k' ? '屏显 4K（长边 3840）' : '印前 CMYK/PDF-X @300dpi'}
            </p>
          </button>
          <button
            type="button"
            className={`panel${step === 2 ? ' on' : ''}`}
            onClick={() => setStep(2)}
            style={{ textAlign: 'left', cursor: 'pointer', border: '1px solid var(--border)' }}
          >
            <strong style={{ fontFamily: 'var(--font-ui)' }}>2 · 规格</strong>
            <p style={{ margin: '8px 0 0', fontSize: 13, color: 'var(--text-muted)' }}>
              {kind === 'print' ? 'A4/A3 / 出血 / CMYK' : '确认长边 3840'}
            </p>
          </button>
          <button
            type="button"
            className={`panel${step === 3 ? ' on' : ''}`}
            onClick={() => setStep(3)}
            style={{ textAlign: 'left', cursor: 'pointer', border: '1px solid var(--border)' }}
          >
            <strong style={{ fontFamily: 'var(--font-ui)' }}>3 · 执行</strong>
            <p style={{ margin: '8px 0 0', fontSize: 13, color: 'var(--text-muted)' }}>
              入队超分 / 印前 PDF-X
            </p>
          </button>
        </div>

        {step === 1 && (
          <div className="panel" style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
            <button
              type="button"
              className={`btn ${kind === '4k' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => {
                setKind('4k')
                setStep(2)
              }}
            >
              屏显 4K
            </button>
            <button
              type="button"
              className={`btn ${kind === 'print' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => {
                setKind('print')
                setStep(2)
              }}
            >
              印刷最小包 (W1.5)
            </button>
            <p style={{ width: '100%', margin: 0, fontSize: 13, color: 'var(--text-muted)' }}>
              当前预览主图 {asset ? `${asset.w}×${asset.h}` : '（无）'} · 非 4K 成品
            </p>
          </div>
        )}

        {step === 2 && kind === '4k' && (
          <div className="panel">
            <p style={{ marginTop: 0 }}>
              将把主资产长边重采样为 <strong>3840</strong> 像素（Lanczos 真像素，禁止只改 DPI）。
            </p>
            <div className="field" style={{ maxWidth: 360 }}>
              <label>主资产</label>
              <input value={asset ? `${asset.id.slice(0, 12)}… · ${asset.w}×${asset.h}` : '—'} readOnly />
            </div>
            <button type="button" className="btn btn-primary" disabled={busy || !asset} onClick={() => void onConfirmExport()}>
              确认入队 4K 导出
            </button>
            <button type="button" className="btn btn-secondary" style={{ marginLeft: 8 }} onClick={() => void openFolder()}>
              打开文件夹
            </button>
          </div>
        )}

        {step === 2 && kind === 'print' && (
          <div className="spec-grid">
            <div className="panel">
              <div className="field">
                <label>尺寸模板</label>
                <select value={template} onChange={(e) => setTemplate(e.target.value)}>
                  <option value="A4_portrait">A4 竖 210×297 mm</option>
                  <option value="A3_portrait">A3 竖 297×420 mm</option>
                  <option value="custom">自定义 mm</option>
                </select>
              </div>
              {template === 'custom' && (
                <div style={{ display: 'flex', gap: 8 }}>
                  <div className="field" style={{ flex: 1 }}>
                    <label>宽 mm</label>
                    <input type="number" value={customW} onChange={(e) => setCustomW(Number(e.target.value))} />
                  </div>
                  <div className="field" style={{ flex: 1 }}>
                    <label>高 mm</label>
                    <input type="number" value={customH} onChange={(e) => setCustomH(Number(e.target.value))} />
                  </div>
                </div>
              )}
              <div className="field">
                <label>CMYK 色彩配置</label>
                <select value={cmykProfile} onChange={(e) => setCmykProfile(e.target.value)}>
                  {(cmykProfiles.length
                    ? cmykProfiles
                    : [
                        { id: 'iso_coated_v2', label: 'ISO Coated v2 (FOGRA39 · 欧洲)', available: false },
                        { id: 'swop', label: 'SWOP CMYK (美国网印)', available: true },
                        { id: 'custom', label: '自定义 ICC 文件', available: false },
                      ]
                  ).map((p) => (
                    <option key={p.id} value={p.id} disabled={'available' in p && p.available === false}>
                      {p.label}
                      {'available' in p && p.available === false ? '（未就绪）' : ''}
                    </option>
                  ))}
                </select>
                {activeCmyk && !activeCmyk.available && (
                  <span style={{ fontSize: 12, color: 'var(--danger)' }}>
                    {activeCmyk.hint} · 可在设置页配置默认或换 SWOP
                  </span>
                )}
                {activeCmyk?.available && activeCmyk.output_condition && (
                  <span style={{ fontSize: 12, color: 'var(--text-faint)' }}>
                    {activeCmyk.icc_file} · {activeCmyk.output_condition}
                  </span>
                )}
              </div>
              <div className="field">
                <label>出血 mm（每边）</label>
                <input
                  type="number"
                  min={0}
                  max={10}
                  step={0.5}
                  value={bleedMm}
                  onChange={(e) => setBleedMm(Number(e.target.value))}
                />
              </div>
              <div className="field">
                <label>trim 像素</label>
                <input
                  value={
                    printSpec
                      ? `${printSpec.trim_width_px ?? printSpec.width_px} × ${printSpec.trim_height_px ?? printSpec.height_px} px`
                      : '…'
                  }
                  readOnly
                />
              </div>
              <div className="field">
                <label>含出血像素</label>
                <input
                  value={
                    printSpec
                      ? `${printSpec.bleed_width_px} × ${printSpec.bleed_height_px} px`
                      : '…'
                  }
                  readOnly
                />
              </div>
              <div className="field">
                <label>主资产</label>
                <input value={asset ? `${asset.id.slice(0, 12)}…` : '—'} readOnly />
              </div>
              <button
                type="button"
                className="btn btn-primary"
                disabled={busy || !asset || !printSpec || activeCmyk?.available === false}
                onClick={() => void onConfirmExport()}
              >
                确认入队印前导出
              </button>
            </div>
            <div className="panel">
              <h3 style={{ margin: '0 0 8px', fontFamily: 'var(--font-ui)', fontSize: 13 }}>印刷说明.txt 预览</h3>
              <div className="readme">{readmePreview}</div>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="panel">
            <p style={{ marginTop: 0 }}>{busy ? '导出执行中…' : lastPath ? `最近输出：${lastPath}` : '等待确认入队'}</p>
            <button type="button" className="btn btn-secondary" onClick={() => void openFolder()}>
              打开文件夹
            </button>
            <button type="button" className="btn btn-ghost" style={{ marginLeft: 8 }} onClick={() => setStep(1)}>
              重新选择类型
            </button>
          </div>
        )}

        <h2 style={{ fontFamily: 'var(--font-ui)', fontSize: 14, margin: '28px 0 12px' }}>历史</h2>
        <div className="table-wrap">
          <table className="data">
            <thead>
              <tr>
                <th className="num">#</th>
                <th>类型</th>
                <th>规格</th>
                <th>时间</th>
                <th>路径</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h, i) => (
                <tr key={h.id}>
                  <td className="num">{i + 1}</td>
                  <td>{h.kind === '4k' ? '4K' : '印前'}</td>
                  <td>
                    {h.kind === '4k'
                      ? `${h.spec.long_edge ?? 3840} 长边`
                      : `${h.spec.template ?? ''} ${h.spec.bleed_width_px ?? h.spec.width_px ?? ''}×${h.spec.bleed_height_px ?? h.spec.height_px ?? ''}${h.spec.pdf ? ' · PDF' : ''}`}
                  </td>
                  <td>{h.created_at}</td>
                  <td style={h.path_missing ? { color: 'var(--danger)' } : undefined}>
                    {h.path_missing ? '丢失' : h.path}
                  </td>
                </tr>
              ))}
              {history.length === 0 && (
                <tr>
                  <td colSpan={5} style={{ color: 'var(--text-muted)' }}>
                    暂无导出记录
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  )
}
