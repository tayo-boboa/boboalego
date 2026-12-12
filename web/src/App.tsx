import { useEffect, useState } from 'react'
import { exitSession, getSession, type Session } from './api'
import Ask from './screens/Ask'
import AvatarPicker from './screens/AvatarPicker'
import BuildBoard from './screens/BuildBoard'
import BuildLibrary from './screens/BuildLibrary'
import Approvals from './screens/Approvals'
import CoachEvaluation from './screens/CoachEvaluation'
import Logs from './screens/Logs'
import Entry from './screens/Entry'
import FooterDancer from './components/FooterDancer'
import GameLab from './screens/GameLab'
import Home from './screens/Home'
import SessionBoard from './screens/SessionBoard'
import Sessions from './screens/Sessions'
import './styles.css'

type HealthState = 'loading' | 'online' | 'offline'

async function checkHealth(): Promise<HealthState> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), 1000)
  try {
    const response = await fetch('/api/health', {
      signal: controller.signal,
    })
    if (!response.ok) {
      return 'offline'
    }
    const body = (await response.json()) as { offline?: boolean }
    return body.offline ? 'offline' : 'online'
  } catch {
    return 'offline'
  } finally {
    window.clearTimeout(timer)
  }
}
type View =
  | 'loading'
  | 'entry'
  | 'avatars'
  | 'home'
  | 'sessions'
  | 'session'
  | 'build'
  | 'gameLab'
  | 'buildLibrary'
  | 'ask'
  | 'coach'
  | 'approvals'
  | 'logs'
type BuildMode = 'curriculum' | 'game'

function LeafMark() {
  return (
    <svg
      className="brand-mark"
      viewBox="0 0 64 64"
      role="img"
      aria-label="BoboaConsul leaf"
    >
      <rect width="64" height="64" rx="16" fill="currentColor" />
      <path
        d="M31.5 49V27.5c0-6.4 4.7-11.5 12.5-13.5-.7 9.8-5.2 15.2-12.5 16.5M31.5 35.5c-7.5-.6-11.8-4.4-12.5-12.5 7.4 1.3 11.5 5.4 12.5 12.5Z"
        fill="none"
        stroke="#fbf8f1"
        strokeWidth="3.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="31.5" cy="49" r="2.6" fill="#e9a23b" />
    </svg>
  )
}

function App() {
  const [view, setView] = useState<View>('loading')
  const [session, setSession] = useState<Session | null>(null)
  const [healthState, setHealthState] = useState<HealthState>('loading')
  const [sessionNumber, setSessionNumber] = useState<number | null>(null)
  const [buildId, setBuildId] = useState<string | null>(null)
  const [buildMode, setBuildMode] = useState<BuildMode>('curriculum')
  const [buildReturnView, setBuildReturnView] = useState<View>('session')

  useEffect(() => {
    let cancelled = false

    void checkHealth().then((state) => {
      if (!cancelled) {
        setHealthState(state)
      }
    })

    getSession()
      .then((restored) => {
        if (cancelled) {
          return
        }
        setSession(restored)
        setView(restored.account === 'pending' ? 'avatars' : 'home')
      })
      .catch(() => {
        if (!cancelled) {
          setView('entry')
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  function acceptSession(next: Session) {
    setSession(next)
    setView(next.account === 'pending' ? 'avatars' : 'home')
  }

  async function switchAccount() {
    try {
      await exitSession()
    } finally {
      setSession(null)
      setSessionNumber(null)
      setBuildId(null)
      setView('entry')
    }
  }

  function openBuild(
    nextBuildId: string,
    mode: BuildMode,
    returnView: View,
  ) {
    setBuildId(nextBuildId)
    setBuildMode(mode)
    setBuildReturnView(returnView)
    setView('build')
  }

  function retryHealth() {
    setHealthState('loading')
    void checkHealth().then(setHealthState)
  }

  const statusLabel =
    healthState === 'online'
      ? 'API connected'
      : healthState === 'offline'
        ? 'Offline mode'
        : 'Checking API'

  return (
    <div className="site-shell">
      <header className="topbar site-width">
        <a className="brand" href="/" aria-label="BoboaConsul home">
          <LeafMark />
          <span className="brand-copy">
            <strong className="brand-name">BoboaConsul</strong>
            <span className="brand-club">NorthHag Lego Club</span>
          </span>
        </a>
        <div
          className={`status status--${healthState}`}
          role="status"
          aria-live="polite"
        >
          <span className="status-dot" aria-hidden="true" />
          {statusLabel}
        </div>
      </header>

      {healthState === 'offline' ? (
        <div className="offline-banner site-width" role="status">
          <span>
            Offline mode — using saved session packs. Answers come from club
            sources only.
          </span>
          <button
            className="button button--quiet"
            type="button"
            onClick={retryHealth}
          >
            Retry
          </button>
        </div>
      ) : null}

      {view === 'loading' ? (
        <main className="site-width auth-main">
          <p className="loading-card" role="status">
            Starting BoboaConsul…
          </p>
        </main>
      ) : null}

      {view === 'entry' ? (
        <Entry
          healthState={healthState}
          onSession={acceptSession}
          onOpenCoach={() => setView('coach')}
          onOpenApprovals={() => setView('approvals')}
          onOpenLogs={() => setView('logs')}
        />
      ) : null}

      {view === 'coach' ? (
        <CoachEvaluation
          onClose={() => setView('entry')}
          onOpenApprovals={() => setView('approvals')}
          onOpenLogs={() => setView('logs')}
        />
      ) : null}

      {view === 'approvals' ? (
        <Approvals onClose={() => setView('entry')} />
      ) : null}

      {view === 'logs' ? (
        <Logs onClose={() => setView('entry')} />
      ) : null}

      {view === 'avatars' && session ? (
        <AvatarPicker
          session={session}
          onSession={acceptSession}
          onBack={() => void switchAccount()}
        />
      ) : null}

      {view === 'home' && session ? (
        <Home
          session={session}
          onSwitch={() => void switchAccount()}
          onSessions={() => setView('sessions')}
          onGameLab={() => setView('gameLab')}
          onAsk={() => setView('ask')}
        />
      ) : null}

      {view === 'sessions' && session ? (
        <Sessions
          onOpenSession={(number) => {
            setSessionNumber(number)
            setView('session')
          }}
          onBack={() => setView('home')}
        />
      ) : null}

      {view === 'session' && session && sessionNumber !== null ? (
        <SessionBoard
          sessionNumber={sessionNumber}
          ageMode={session.mode}
          onBack={() => setView('sessions')}
          onOpenBuild={(nextBuildId, mode) =>
            openBuild(nextBuildId, mode, 'session')
          }
        />
      ) : null}

      {view === 'gameLab' && session ? (
        <GameLab
          onBack={() => setView('home')}
          onOpenLibrary={() => setView('buildLibrary')}
          onOpenBuild={(nextBuildId, mode) =>
            openBuild(nextBuildId, mode, 'gameLab')
          }
        />
      ) : null}

      {view === 'buildLibrary' && session ? (
        <BuildLibrary
          onBack={() => setView('gameLab')}
          onOpenBuild={(nextBuildId) =>
            openBuild(nextBuildId, 'game', 'buildLibrary')
          }
        />
      ) : null}

      {view === 'ask' && session ? (
        <Ask ageMode={session.mode} onBack={() => setView('home')} />
      ) : null}

      {view === 'build' && session && buildId ? (
        <BuildBoard
          buildId={buildId}
          mode={buildMode}
          ageMode={session.mode}
          onBack={() => setView(buildReturnView)}
        />
      ) : null}

      <footer className="footer site-width">
        <div className="footer-brand">
          <strong>BoboaConsul</strong>
          <span className="footer-club">NorthHag Lego Club</span>
        </div>
        <p className="footer-note">
          Local-first · Built for grades 2–7 · BoboaConsul v0.1
        </p>
        <FooterDancer />
      </footer>
    </div>
  )
}

export default App
