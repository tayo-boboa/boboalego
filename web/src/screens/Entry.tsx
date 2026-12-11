import { useState, type FormEvent } from 'react'
import {
  ApiRequestError,
  coachLogin,
  enterTeam,
  type Session,
} from '../api'

type HealthState = 'loading' | 'online' | 'offline'

type EntryProps = {
  healthState: HealthState
  onSession: (session: Session) => void
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'The app could not reach the server. Ask your coach.'
}

export default function Entry({ healthState, onSession }: EntryProps) {
  const [teamCode, setTeamCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<'member' | 'visitor' | null>(null)
  const [coachOpen, setCoachOpen] = useState(false)
  const [pin, setPin] = useState('')
  const [coachError, setCoachError] = useState<string | null>(null)
  const [coachMessage, setCoachMessage] = useState<string | null>(null)
  const [coachBusy, setCoachBusy] = useState(false)

  const statusLabel =
    healthState === 'online'
      ? 'API connected'
      : healthState === 'offline'
        ? 'API offline'
        : 'Checking API'

  async function submit(visitor: boolean) {
    const code = teamCode.trim()
    if (!code) {
      setError('Enter the team code first.')
      return
    }
    setError(null)
    setBusy(visitor ? 'visitor' : 'member')
    try {
      const session = await enterTeam(code, visitor)
      onSession(session)
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(null)
    }
  }

  function onTeamSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void submit(false)
  }

  async function onCoachSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setCoachError(null)
    setCoachMessage(null)
    setCoachBusy(true)
    try {
      await coachLogin(pin)
      setPin('')
      setCoachMessage('Coach access granted. The dashboard arrives next.')
    } catch (caught) {
      setCoachError(errorMessage(caught))
    } finally {
      setCoachBusy(false)
    }
  }

  return (
    <main className="site-width auth-main">
      <section className="auth-layout" aria-labelledby="entry-title">
        <div className="auth-copy">
          <p className="eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            Boboa-Lego club companion
          </p>
          <h1 id="entry-title">
            One calm place for <span>building</span>, asking, and remembering.
          </h1>
          <p className="lede">
            Enter with your team code to pick an avatar. Visitors can explore
            session boards, games, and builds without opening the team’s saved
            work.
          </p>
          <ul className="promise-list">
            <li>No accounts for kids.</li>
            <li>No open web at answer time.</li>
            <li>Everything stays on this laptop.</li>
          </ul>
        </div>

        <div className="entry-card">
          <div className="entry-card__top">
            <span className="card-kicker">Team entry</span>
            <button
              className="coach-gear"
              type="button"
              onClick={() => {
                setCoachOpen(true)
                setCoachError(null)
                setCoachMessage(null)
              }}
              aria-label="Coach sign in"
            >
              Coach
            </button>
          </div>

          <h2>Start with your team code.</h2>
          <p className="entry-help">
            Your coach has the code. It is not a password for a personal
            account.
          </p>

          <form onSubmit={onTeamSubmit} className="entry-form">
            <label className="field">
              <span>Team code</span>
              <input
                className="input"
                value={teamCode}
                onChange={(event) => setTeamCode(event.target.value)}
                autoComplete="off"
                autoFocus
                spellCheck={false}
                placeholder="e.g. TEAM1234"
                aria-describedby={error ? 'entry-error' : undefined}
              />
            </label>

            {error ? (
              <p className="error-banner" id="entry-error" role="alert">
                {error}
              </p>
            ) : null}

            <button
              className="button button--primary button--wide"
              type="submit"
              disabled={busy !== null}
            >
              {busy === 'member' ? 'Checking code…' : 'Enter as team member'}
            </button>
          </form>

          <div className="or-divider">
            <span>or</span>
          </div>

          <button
            className="button button--visitor button--wide"
            type="button"
            disabled={busy !== null}
            onClick={() => void submit(true)}
          >
            {busy === 'visitor' ? 'Opening visitor mode…' : 'Visit as a guest'}
          </button>
          <p className="visitor-note">
            Visitor mode opens session boards, games, and builds. Avatars,
            profiles, and saved projects stay with the team.
          </p>

          <div className={`entry-status entry-status--${healthState}`}>
            <span className="status-dot" aria-hidden="true" />
            {statusLabel}
          </div>
        </div>
      </section>

      {coachOpen ? (
        <div
          className="modal-backdrop"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              setCoachOpen(false)
            }
          }}
        >
          <section
            className="modal-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="coach-title"
          >
            <div className="modal-card__top">
              <span className="card-kicker">Coach</span>
              <button
                type="button"
                className="icon-button"
                onClick={() => setCoachOpen(false)}
                aria-label="Close coach sign in"
              >
                ×
              </button>
            </div>
            <h2 id="coach-title">Coach sign in</h2>
            <p className="entry-help">
              The PIN is separate from the team code.
            </p>
            <form onSubmit={onCoachSubmit} className="entry-form">
              <label className="field">
                <span>Coach PIN</span>
                <input
                  className="input"
                  value={pin}
                  onChange={(event) => setPin(event.target.value)}
                  inputMode="numeric"
                  autoComplete="off"
                  type="password"
                  autoFocus
                />
              </label>
              {coachError ? (
                <p className="error-banner" role="alert">
                  {coachError}
                </p>
              ) : null}
              {coachMessage ? (
                <p className="success-banner" role="status">
                  {coachMessage}
                </p>
              ) : null}
              <button
                className="button button--primary button--wide"
                type="submit"
                disabled={coachBusy}
              >
                {coachBusy ? 'Checking PIN…' : 'Open coach access'}
              </button>
            </form>
          </section>
        </div>
      ) : null}
    </main>
  )
}
