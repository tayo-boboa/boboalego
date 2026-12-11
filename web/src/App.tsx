import { useEffect, useState } from 'react'
import { exitSession, getSession, type Session } from './api'
import AvatarPicker from './screens/AvatarPicker'
import BuildBoard from './screens/BuildBoard'
import Entry from './screens/Entry'
import GameLab from './screens/GameLab'
import Home from './screens/Home'
import SessionBoard from './screens/SessionBoard'
import Sessions from './screens/Sessions'
import FunCameo from './components/FunCameo'
import './styles.css'

type HealthState = 'loading' | 'online' | 'offline'
type View =
  | 'loading'
  | 'entry'
  | 'avatars'
  | 'home'
  | 'sessions'
  | 'session'
  | 'build'
  | 'gameLab'
type BuildMode = 'curriculum' | 'game'

function LeafMark() {
  return (
    <svg
      className="brand-mark"
      viewBox="0 0 64 64"
      role="img"
      aria-label="Boboa-Lego leaf"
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

    fetch('/api/health')
      .then((response) => {
        if (!response.ok) {
          throw new Error('Health check failed')
        }
        return response.json()
      })
      .then(() => {
        if (!cancelled) {
          setHealthState('online')
        }
      })
      .catch(() => {
        if (!cancelled) {
          setHealthState('offline')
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

  const statusLabel =
    healthState === 'online'
      ? 'API connected'
      : healthState === 'offline'
        ? 'API offline'
        : 'Checking API'

  const showFunCameo =
    view === 'home' ||
    view === 'sessions' ||
    view === 'session' ||
    view === 'build' ||
    view === 'gameLab'

  return (
    <div className="site-shell">
      <header className="topbar site-width">
        <a className="brand" href="/" aria-label="Boboa-Lego home">
          <LeafMark />
          <span className="brand-copy">
            <strong className="brand-name">
              <span className="sr-only">Boboa-Lego</span>
              <span aria-hidden="true">
                Boboa-
                <span className="brand-lego">
                  <span>L</span>
                  <span>e</span>
                  <span>g</span>
                  <span>o</span>
                </span>
              </span>
            </strong>
            <span>Club companion</span>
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

      {view === 'loading' ? (
        <main className="site-width auth-main">
          <p className="loading-card" role="status">
            Starting the companion…
          </p>
        </main>
      ) : null}

      {view === 'entry' ? (
        <Entry healthState={healthState} onSession={acceptSession} />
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
          onOpenBuild={(nextBuildId, mode) =>
            openBuild(nextBuildId, mode, 'gameLab')
          }
        />
      ) : null}

      {view === 'build' && session && buildId ? (
        <BuildBoard
          buildId={buildId}
          mode={buildMode}
          onBack={() => setView(buildReturnView)}
        />
      ) : null}

      <footer className="footer site-width">
        <span>Local-first · Built for grades 2–7</span>
        <span>Boboa-Lego v0.1</span>
      </footer>

      {showFunCameo ? <FunCameo /> : null}
    </div>
  )
}

export default App
