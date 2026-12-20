import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react'

type ToastApi = { push: (msg: string) => void }

const ToastCtx = createContext<ToastApi>({ push: () => undefined })

export function useToast() {
  return useContext(ToastCtx)
}

/** 单 toast · 不洪泛（T-COMM-01） */
export function ToastHost({ children }: { children: ReactNode }) {
  const [msg, setMsg] = useState<string | null>(null)
  const timer = useRef<number | null>(null)

  const push = useCallback((text: string) => {
    setMsg(text)
    if (timer.current) window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setMsg(null), 4200)
  }, [])

  const api = useMemo(() => ({ push }), [push])

  return (
    <ToastCtx.Provider value={api}>
      {children}
      {msg && (
        <div className="xf-toast" role="status">
          {msg}
        </div>
      )}
    </ToastCtx.Provider>
  )
}
