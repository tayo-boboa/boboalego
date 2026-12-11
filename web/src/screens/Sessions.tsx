import { useEffect, useState } from 'react'
import {
  ApiRequestError,
  getSessions,
  type SessionSummary,
} from '../api'

type SessionsProps = {
  onOpenSession: (number: number) => void
  onBack: () => void
}

const SESSION_EMOJI = ['🌱', '🦜', '🐒', '🐸', '🦋', '🐍', '🌺', '🦎', '🍃', '🌳']

function emojiFor(number: number): string {
  return SESSION_EMOJI[(number - 1) % SESSION_EMOJI.length]
}

export default function Sessions({ onOpenSession, onBack }: SessionsProps) {
  const [sessions, setSessions] = useState<SessionSummary[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getSessions()
      .then((items) => {
        if (!cancelled) {
          setSessions(items)
        }
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(
            caught instanceof ApiRequestError
              ? caught.message
              : 'Sessions could not load.',
          )
        }
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <main className="site-width home-main">
      <section className="screen-heading">
        <div>
          <button className="back-link" type="button" onClick={onBack}>
            ← Home
          </button>
          <p className="eyebrow">Curriculum</p>
          <h1>Sessions</h1>
          <p className="lede">
            Ten session boards, each with the slide deck, build board, and
            engineering notebook pages from the curriculum.
          </p>
        </div>
      </section>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {!error && sessions.length === 0 ? (
        <p className="empty-state" role="status">
          Loading sessions…
        </p>
      ) : null}

      <div className="session-grid">
        {sessions.map((session) => (
          <button
            className="session-card"
            key={session.session_id}
            type="button"
            data-emoji={emojiFor(session.number)}
            onClick={() => onOpenSession(session.number)}
          >
            <span className="session-card__badge" aria-hidden="true">
              <span className="session-card__emoji">
                {emojiFor(session.number)}
              </span>
              <span className="session-card__number">
                {String(session.number).padStart(2, '0')}
              </span>
            </span>
            <span className="session-card__body">
              <strong>{session.title}</strong>
              <span>
                {session.slide_count} slides · {session.supplement_count}{' '}
                supplements
              </span>
              <span className="session-card__builds">
                {session.builds.length > 0
                  ? session.builds.map((build) => build.title).join(' · ')
                  : 'Open prototyping session'}
              </span>
            </span>
            <span className="session-card__arrow" aria-hidden="true">
              →
            </span>
          </button>
        ))}
      </div>
    </main>
  )
}
