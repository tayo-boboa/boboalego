import { useEffect, useRef, useState } from 'react'
import {
  coachLogout,
  exitSession,
  getCoachSession,
  getSession,
  type Session,
} from './api'
import Ask from './screens/Ask'
import AvatarPicker from './screens/AvatarPicker'
import BuildBoard from './screens/BuildBoard'
import BuildLibrary from './screens/BuildLibrary'
import Approvals from './screens/Approvals'
import CoachEvaluation from './screens/CoachEvaluation'
import CoachQr from './screens/CoachQr'
import Logs from './screens/Logs'
import PulsePanel from './screens/Pulse'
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
  | 'pulse'
  | 'share'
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
  const [coachAuthed, setCoachAuthed] = useState(false)

  const isCoachView =
    view === 'coach' ||
    view === 'approvals' ||
    view === 'logs' ||
    view === 'pulse' ||
    view === 'share'

  useEffect(() => {
    let cancelled = false

    void checkHealth().then((state) => {
      if (!cancelled) {
        setHealthState(state)
      }
    })

    getCoachSession()
      .then((authed) => {
        if (!cancelled) {
          setCoachAuthed(authed)
        }
      })
      .catch(() => {})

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

  // Idle logout: only real user input counts. A background poll must not
  // keep an abandoned session alive; the server enforces the same 15 minutes.
  const lastActivity = useRef(Date.now())

  useEffect(() => {
    const touch = () => {
      lastActivity.current = Date.now()
    }
    window.addEventListener('pointerdown', touch, { passive: true })
    window.addEventListener('keydown', touch)
    window.addEventListener('touchstart', touch, { passive: true })
    document.addEventListener('visibilitychange', touch)

    const idleLimitMs =
      session?.account === 'visitor'
        ? 2 * 60 * 60 * 1000
        : 15 * 60 * 1000
    const timer = window.setInterval(() => {
      if (Date.now() - lastActivity.current < idleLimitMs) {
        return
      }
      if (coachAuthed) {
        void coachLogout()
          .catch(() => {})
          .finally(() => {
            setCoachAuthed(false)
            setView(session ? 'home' : 'entry')
          })
      } else if (session) {
        void exitSession()
          .catch(() => {})
          .finally(() => {
            setSession(null)
            setSessionNumber(null)
            setBuildId(null)
            setView('entry')
          })
      }
    }, 60000)

    return () => {
      window.removeEventListener('pointerdown', touch)
      window.removeEventListener('keydown', touch)
      window.removeEventListener('touchstart', touch)
      document.removeEventListener('visibilitychange', touch)
      window.clearInterval(timer)
    }
  }, [coachAuthed, session])

  async function exitCoach() {
    try {
      await coachLogout()
    } finally {
      setCoachAuthed(false)
      setView(session ? 'home' : 'entry')
    }
  }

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

      {isCoachView && coachAuthed ? (
        <nav className="coach-nav site-width" aria-label="Coach pages">
          <span className="coach-nav__label">Coach</span>
          <button
            type="button"
            aria-current={view === 'coach' ? 'page' : undefined}
            onClick={() => setView('coach')}
          >
            Workspace
          </button>
          <button
            type="button"
            aria-current={view === 'approvals' ? 'page' : undefined}
            onClick={() => setView('approvals')}
          >
            Approvals
          </button>
          <button
            type="button"
            aria-current={view === 'logs' ? 'page' : undefined}
            onClick={() => setView('logs')}
          >
            Safety log
          </button>
          <button
            type="button"
            aria-current={view === 'pulse' ? 'page' : undefined}
            onClick={() => setView('pulse')}
          >
            Pulse
          </button>
          <button
            type="button"
            aria-current={view === 'share' ? 'page' : undefined}
            onClick={() => setView('share')}
          >
            Share
          </button>
          <button
            className="coach-nav__exit"
            type="button"
            onClick={() => void exitCoach()}
          >
            Exit coach
          </button>
        </nav>
      ) : null}

      {view === 'entry' || (isCoachView && !coachAuthed) ? (
        <Entry
          healthState={healthState}
          coachAuthed={coachAuthed}
          onSession={acceptSession}
          onCoachAuthed={() => setCoachAuthed(true)}
          onExitCoach={() => void exitCoach()}
          onOpenCoach={() => setView('coach')}
          onOpenApprovals={() => setView('approvals')}
          onOpenLogs={() => setView('logs')}
          onOpenPulse={() => setView('pulse')}
          onOpenShare={() => setView('share')}
        />
      ) : null}

      {view === 'coach' && coachAuthed ? (
        <CoachEvaluation
          onClose={() => void exitCoach()}
          onOpenApprovals={() => setView('approvals')}
          onOpenLogs={() => setView('logs')}
          onOpenPulse={() => setView('pulse')}
          onOpenShare={() => setView('share')}
        />
      ) : null}

      {view === 'approvals' && coachAuthed ? (
        <Approvals onClose={() => setView('coach')} />
      ) : null}

      {view === 'logs' && coachAuthed ? (
        <Logs onClose={() => setView('coach')} />
      ) : null}

      {view === 'pulse' && coachAuthed ? (
        <PulsePanel onClose={() => setView('coach')} />
      ) : null}

      {view === 'share' && coachAuthed ? (
        <CoachQr onClose={() => setView('coach')} />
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
