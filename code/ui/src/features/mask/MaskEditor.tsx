import { useEffect, useRef, useState, type MutableRefObject, type PointerEvent } from 'react'

type Tool = 'brush' | 'eraser'

type Props = {
  imageUrl: string | null
  enabled: boolean
  onPaintedChange: (hasPaint: boolean) => void
  canvasRefOut?: MutableRefObject<HTMLCanvasElement | null>
}

/**
 * 蒙版涂抹 · 对齐 mock 01d：青色=将重绘区域
 */
export function MaskEditor({ imageUrl, enabled, onPaintedChange, canvasRefOut }: Props) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const [tool, setTool] = useState<Tool>('brush')
  const drawing = useRef(false)
  const painted = useRef(false)

  useEffect(() => {
    if (canvasRefOut) canvasRefOut.current = canvasRef.current
  })

  useEffect(() => {
    const c = canvasRef.current
    if (!c || !imageUrl) return
    const ctx = c.getContext('2d')
    if (!ctx) return
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      c.width = img.naturalWidth || 512
      c.height = img.naturalHeight || 512
      ctx.clearRect(0, 0, c.width, c.height)
      painted.current = false
      onPaintedChange(false)
    }
    img.src = imageUrl
  }, [imageUrl, onPaintedChange])

  function paintAt(e: PointerEvent) {
    const c = canvasRef.current
    if (!c || !enabled) return
    const ctx = c.getContext('2d')
    if (!ctx) return
    const rect = c.getBoundingClientRect()
    const x = ((e.clientX - rect.left) / rect.width) * c.width
    const y = ((e.clientY - rect.top) / rect.height) * c.height
    const r = Math.max(8, c.width * 0.03)
    ctx.beginPath()
    ctx.arc(x, y, r, 0, Math.PI * 2)
    if (tool === 'brush') {
      ctx.fillStyle = 'rgba(13, 92, 99, 0.55)'
      ctx.fill()
      // also stamp opaque white into alpha channel for export
      painted.current = true
      onPaintedChange(true)
    } else {
      ctx.clearRect(x - r, y - r, r * 2, r * 2)
    }
  }

  function clearMask() {
    const c = canvasRef.current
    if (!c) return
    const ctx = c.getContext('2d')
    if (!ctx) return
    ctx.clearRect(0, 0, c.width, c.height)
    painted.current = false
    onPaintedChange(false)
  }

  /** Export white-on-black mask PNG for Comfy LoadImageMask(channel=red). */
  async function exportMaskBlob(): Promise<Blob | null> {
    const c = canvasRef.current
    if (!c || !painted.current) return null
    const out = document.createElement('canvas')
    out.width = c.width
    out.height = c.height
    const octx = out.getContext('2d')
    if (!octx) return null
    octx.fillStyle = '#000'
    octx.fillRect(0, 0, out.width, out.height)
    const src = c.getContext('2d')
    if (!src) return null
    const data = src.getImageData(0, 0, c.width, c.height)
    const dst = octx.createImageData(c.width, c.height)
    for (let i = 0; i < data.data.length; i += 4) {
      const a = data.data[i + 3]
      const v = a > 20 ? 255 : 0
      dst.data[i] = v
      dst.data[i + 1] = v
      dst.data[i + 2] = v
      dst.data[i + 3] = 255
    }
    octx.putImageData(dst, 0, 0)
    return new Promise((resolve) => out.toBlob((b) => resolve(b), 'image/png'))
  }

  // expose export via dataset hack on canvas element
  useEffect(() => {
    const c = canvasRef.current as HTMLCanvasElement & {
      __exportMask?: () => Promise<Blob | null>
      __clearMask?: () => void
    } | null
    if (!c) return
    c.__exportMask = exportMaskBlob
    c.__clearMask = clearMask
  })

  if (!enabled) return null

  return (
    <>
      <div style={{ position: 'absolute', left: 16, top: 16, display: 'flex', gap: 6, zIndex: 3 }}>
        <button
          type="button"
          className={`btn ${tool === 'brush' ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => setTool('brush')}
        >
          画笔
        </button>
        <button
          type="button"
          className={`btn ${tool === 'eraser' ? 'btn-primary' : 'btn-secondary'}`}
          onClick={() => setTool('eraser')}
        >
          橡皮
        </button>
        <button type="button" className="btn btn-ghost" onClick={clearMask}>
          清除蒙版
        </button>
      </div>
      <canvas
        ref={canvasRef}
        className="mask-canvas"
        style={{
          position: 'absolute',
          inset: 40,
          width: 'calc(100% - 80px)',
          height: 'calc(100% - 80px)',
          zIndex: 2,
          cursor: 'crosshair',
          touchAction: 'none',
        }}
        onPointerDown={(e) => {
          drawing.current = true
          ;(e.target as HTMLCanvasElement).setPointerCapture(e.pointerId)
          paintAt(e)
        }}
        onPointerMove={(e) => {
          if (drawing.current) paintAt(e)
        }}
        onPointerUp={() => {
          drawing.current = false
        }}
      />
      <div
        style={{
          position: 'absolute',
          right: 16,
          bottom: 16,
          fontSize: 12,
          background: '#fff',
          border: '1px solid var(--border)',
          padding: '6px 10px',
          borderRadius: 4,
          color: 'var(--text-muted)',
          zIndex: 3,
        }}
      >
        青色区域 = 将重绘 · 无蒙版不可提交 inpaint
      </div>
    </>
  )
}

export type MaskCanvasEl = HTMLCanvasElement & {
  __exportMask?: () => Promise<Blob | null>
  __clearMask?: () => void
}
