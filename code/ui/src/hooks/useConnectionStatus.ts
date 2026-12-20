import { useCallback, useEffect, useState } from 'react'
import { fetchSettings } from '../api/settings'

export function useConnectionStatus() {
  /** null = 尚未拉到设置（检查中），勿当成「未测通」 */
  const [ok, setOk] = useState<boolean | null>(null)
  const [label, setLabel] = useState('检查中…')
  const [expandOn, setExpandOn] = useState(false)

  const refresh = useCallback(async () => {
    try {
      const s = await fetchSettings()
      const connected = s.comfy_last_test_ok === true
      setOk(connected)
      setLabel(connected ? '本机已连接' : 'Comfy 未测通')
      setExpandOn(Boolean(s.prompt_expand_enabled))
    } catch {
      setOk(false)
      setLabel('编排离线')
    }
  }, [])

  useEffect(() => {
    void refresh()
    const onFocus = () => void refresh()
    const onVis = () => {
      if (document.visibilityState === 'visible') void refresh()
    }
    window.addEventListener('focus', onFocus)
    document.addEventListener('visibilitychange', onVis)
    return () => {
      window.removeEventListener('focus', onFocus)
      document.removeEventListener('visibilitychange', onVis)
    }
  }, [refresh])

  return { ok, label, expandOn, refresh }
}
