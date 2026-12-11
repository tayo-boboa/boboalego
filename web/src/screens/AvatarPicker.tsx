import { useState } from 'react'
import {
  ApiRequestError,
  ageLabel,
  enterVisitorFromPending,
  modeLabel,
  selectMember,
  type Avatar,
  type Session,
} from '../api'

type AvatarPickerProps = {
  session: Session
  onSession: (session: Session) => void
  onBack: () => void
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'That did not work. Ask your coach.'
}

export default function AvatarPicker({
  session,
  onSession,
  onBack,
}: AvatarPickerProps) {
  const [busy, setBusy] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const avatars = session.avatars ?? []

  async function choose(avatar: Avatar) {
    setBusy(avatar.id)
    setError(null)
    try {
      onSession(await selectMember(avatar.id))
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(null)
    }
  }

  async function visit() {
    setBusy('visitor')
    setError(null)
    try {
      onSession(await enterVisitorFromPending())
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(null)
    }
  }

  return (
    <main className="site-width auth-main">
      <section className="picker-panel" aria-labelledby="picker-title">
        <div className="picker-head">
          <p className="eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {session.team.name}
          </p>
          <h1 id="picker-title">Who is building today?</h1>
          <p className="lede">
            Pick your avatar. Your coach can change these names, icons, and
            modes.
          </p>
        </div>

        {avatars.length > 0 ? (
          <div className="avatar-grid">
            {avatars.map((avatar) => (
              <button
                className="avatar-card"
                key={avatar.id}
                type="button"
                onClick={() => void choose(avatar)}
                disabled={busy !== null}
                aria-label={`Continue as ${avatar.nickname}`}
              >
                <span
                  className={`avatar-mark avatar-mark--${avatar.avatar}`}
                  aria-hidden="true"
                >
                  {avatar.nickname.slice(0, 1).toUpperCase()}
                </span>
                <span className="avatar-name">{avatar.nickname}</span>
                <span className="avatar-meta">{ageLabel(avatar.age_band)}</span>
                <span className="avatar-mode">{modeLabel(avatar.mode)}</span>
              </button>
            ))}
          </div>
        ) : (
          <p className="empty-state">
            No avatars are ready yet. Ask your coach, or continue as a visitor.
          </p>
        )}

        {error ? (
          <p className="error-banner" role="alert">
            {error}
          </p>
        ) : null}

        <div className="picker-actions">
          <button className="button button--ghost" type="button" onClick={onBack}>
            Back
          </button>
          <button
            className="button button--visitor"
            type="button"
            onClick={() => void visit()}
            disabled={busy !== null}
          >
            {busy === 'visitor' ? 'Opening visitor mode…' : 'Continue as visitor'}
          </button>
        </div>
      </section>
    </main>
  )
}
