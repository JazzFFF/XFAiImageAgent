import { useEffect, useState, type ReactNode } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { StudioPage } from './pages/StudioPage'
import { SettingsPage } from './pages/SettingsPage'
import { VersionsPage } from './pages/VersionsPage'
import { QueuePage } from './pages/QueuePage'
import { ExportPage } from './pages/ExportPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { HealthPage } from './pages/HealthPage'
import { OnboardingPage, isOnboardingPending, markOnboardingDone } from './pages/OnboardingPage'
import { AboutPage } from './pages/AboutPage'
import { StatesPage } from './pages/StatesPage'

import { ToastHost } from './features/overlays/ToastHost'
import { ExitConfirmModal } from './features/overlays/ExitConfirmModal'
import { listJobs } from './api/jobs'
import { fetchSettings } from './api/settings'
import { M4_ALIGN } from './align-m4'
import { M6_ALIGN } from './align-m6'

void M4_ALIGN
void M6_ALIGN

function isTauri(): boolean {
  return typeof window !== 'undefined' && '__TAURI_INTERNALS__' in window
}

async function hideMainWindow() {
  if (!isTauri()) return
  const { getCurrentWindow } = await import('@tauri-apps/api/window')
  await getCurrentWindow().hide()
}

async function destroyMainWindow() {
  if (!isTauri()) return
  const { getCurrentWindow } = await import('@tauri-apps/api/window')
  await getCurrentWindow().destroy()
}

function DesktopShell({ children }: { children: ReactNode }) {
  const [exitOpen, setExitOpen] = useState(false)

  useEffect(() => {
    if (!isTauri()) return
    let unlisten: (() => void) | undefined
    void (async () => {
      const { listen } = await import('@tauri-apps/api/event')
      unlisten = await listen('xfai://close-requested', () => {
        void (async () => {
          try {
            const res = await listJobs(50)
            const n = res.items.filter((j) => j.status === 'pending' || j.status === 'running').length
            if (n > 0) setExitOpen(true)
            else await hideMainWindow()
          } catch {
            await hideMainWindow()
          }
        })()
      })
    })()
    return () => {
      unlisten?.()
    }
  }, [])

  return (
    <>
      {children}
      <ExitConfirmModal
        open={exitOpen}
        onDismiss={() => setExitOpen(false)}
        onWaitAndHide={() => {
          setExitOpen(false)
          void hideMainWindow()
        }}
        onAbortAndExit={() => {
          setExitOpen(false)
          void destroyMainWindow()
        }}
      />
    </>
  )
}

function OnboardingGate({ children }: { children: ReactNode }) {
  const loc = useLocation()
  const [bootstrapped, setBootstrapped] = useState(() => !isOnboardingPending())

  useEffect(() => {
    if (bootstrapped) return
    let cancelled = false
    void (async () => {
      try {
        const s = await fetchSettings()
        if (cancelled) return
        if (s.comfy_last_test_ok === true) {
          markOnboardingDone('done')
        }
      } catch {
        /* orch offline — still allow skip via onboarding */
      } finally {
        if (!cancelled) setBootstrapped(true)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [bootstrapped])

  if (!bootstrapped) {
    return (
      <div className="app">
        <div className="page">
          <p className="page-desc">启动中…</p>
        </div>
      </div>
    )
  }

  if (
    isOnboardingPending() &&
    loc.pathname !== '/onboarding' &&
    loc.pathname !== '/settings' &&
    loc.pathname !== '/health' &&
    loc.pathname !== '/about'
  ) {
    return <Navigate to="/onboarding" replace />
  }
  return children
}

export default function App() {
  return (
    <ToastHost>
      <DesktopShell>
        <OnboardingGate>
          <Routes>
            <Route path="/" element={<Navigate to="/studio" replace />} />
            <Route path="/studio" element={<StudioPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/projects" element={<ProjectsPage />} />
            <Route path="/queue" element={<QueuePage />} />
            <Route path="/versions" element={<VersionsPage />} />
            <Route path="/export" element={<ExportPage />} />
            <Route path="/health" element={<HealthPage />} />
            <Route path="/onboarding" element={<OnboardingPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/states" element={<StatesPage />} />
          </Routes>
        </OnboardingGate>
      </DesktopShell>
    </ToastHost>
  )
}
