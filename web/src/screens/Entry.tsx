import { useEffect, useState, type FormEvent } from 'react'
import {
  ApiRequestError,
  coachLogin,
  enterTeam,
  getAssistanceTrace,
  getCoachCredentials,
  getSafetyEvents,
  resetAssistanceTrace,
  saveAssistanceTrace,
  saveCoachCredentials,
  startVisitor,
  type AssistanceTraceState,
  type CoachCredentials,
  type Session,
} from '../api'

type HealthState = 'loading' | 'online' | 'offline'

type EntryProps = {
  healthState: HealthState
  onSession: (session: Session) => void
  coachAuthed?: boolean
  onCoachAuthed?: () => void
  onExitCoach?: () => void
  onOpenCoach?: () => void
  onOpenApprovals?: () => void
  onOpenLogs?: () => void
  onOpenPulse?: () => void
  onOpenShare?: () => void
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'The app could not reach the server. Ask your coach.'
}

export default function Entry({
  healthState,
  onSession,
  coachAuthed = false,
  onCoachAuthed,
  onExitCoach,
  onOpenCoach,
  onOpenApprovals,
  onOpenLogs,
  onOpenPulse,
  onOpenShare,
}: EntryProps) {
  const [teamCode, setTeamCode] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<'member' | 'visitor' | null>(null)
  const [coachOpen, setCoachOpen] = useState(false)
  const [pin, setPin] = useState('')
  const [coachError, setCoachError] = useState<string | null>(null)
  const [coachMessage, setCoachMessage] = useState<string | null>(null)
  const [coachBusy, setCoachBusy] = useState(false)
  const [trace, setTrace] = useState<AssistanceTraceState | null>(null)
  const [traceDraft, setTraceDraft] = useState<{
    enabled: boolean
    content_mode: 'none' | 'redacted'
  }>({ enabled: false, content_mode: 'none' })
  const [traceBusy, setTraceBusy] = useState(false)
  const [traceError, setTraceError] = useState<string | null>(null)
  const [traceMessage, setTraceMessage] = useState<string | null>(null)
  const [credentials, setCredentials] = useState<CoachCredentials | null>(null)
  const [credDraft, setCredDraft] = useState({
    current_pin: '',
    team_code: '',
    coach_pin: '',
  })
  const [credBusy, setCredBusy] = useState(false)
  const [credError, setCredError] = useState<string | null>(null)
  const [credMessage, setCredMessage] = useState<string | null>(null)
  const [urgentOpen, setUrgentOpen] = useState(0)

  useEffect(() => {
    if (!coachAuthed || trace) {
      return
    }
    let cancelled = false
    Promise.all([
      getAssistanceTrace(),
      getCoachCredentials(),
      getSafetyEvents({ acknowledged: false, limit: 1 }),
    ])
      .then(([state, creds, safety]) => {
        if (cancelled) return
        setTrace(state)
        setTraceDraft({
          enabled: state.enabled,
          content_mode: state.content_mode,
        })
        setCredentials(creds)
        setUrgentOpen(safety.counts.urgent_unacknowledged)
      })
      .catch((caught) => {
        if (!cancelled) setTraceError(errorMessage(caught))
      })
    return () => {
      cancelled = true
    }
  }, [coachAuthed, trace])

  const statusLabel =
    healthState === 'online'
      ? 'API connected'
      : healthState === 'offline'
        ? 'Offline mode'
        : 'Checking API'

  async function submitVisitor() {
    setError(null)
    setBusy('visitor')
    try {
      const session = await startVisitor('builder')
      onSession(session)
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(null)
    }
  }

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
      const [state, creds, safety] = await Promise.all([
        getAssistanceTrace(),
        getCoachCredentials(),
        getSafetyEvents({ acknowledged: false, limit: 1 }),
      ])
      setUrgentOpen(safety.counts.urgent_unacknowledged)
      onCoachAuthed?.()
      setTrace(state)
      setTraceDraft({
        enabled: state.enabled,
        content_mode: state.content_mode,
      })
      setCredentials(creds)
      setCredDraft({ current_pin: '', team_code: '', coach_pin: '' })
      setCredError(null)
      setCredMessage(null)
      setCoachMessage(null)
    } catch (caught) {
      setCoachError(errorMessage(caught))
    } finally {
      setCoachBusy(false)
    }
  }

  async function onCredentialsSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setCredError(null)
    setCredMessage(null)
    if (!credDraft.current_pin) {
      setCredError('Enter the current coach PIN to confirm the change.')
      return
    }
    if (!credDraft.team_code.trim() && !credDraft.coach_pin) {
      setCredError('Give a new team code, a new coach PIN, or both.')
      return
    }
    setCredBusy(true)
    try {
      const state = await saveCoachCredentials({
        current_pin: credDraft.current_pin,
        team_code: credDraft.team_code.trim() || undefined,
        coach_pin: credDraft.coach_pin || undefined,
      })
      setCredentials(state)
      setCredDraft({ current_pin: '', team_code: '', coach_pin: '' })
      const parts: string[] = []
      if (state.changed.team_code) {
        parts.push('team code changed (children must enter the new code)')
      }
      if (state.changed.coach_pin) {
        parts.push('coach PIN changed (other coach sessions were signed out)')
      }
      setCredMessage(`Saved: ${parts.join('; ')}.`)
    } catch (caught) {
      setCredError(errorMessage(caught))
    } finally {
      setCredBusy(false)
    }
  }

  async function onTraceSave() {
    setTraceBusy(true)
    setTraceError(null)
    setTraceMessage(null)
    try {
      const state = await saveAssistanceTrace(traceDraft)
      setTrace(state)
      setTraceDraft({
        enabled: state.enabled,
        content_mode: state.content_mode,
      })
      setTraceMessage(state.capture.healthy
        ? 'Saved. Capture applies right away.'
        : 'Saved, but capture is unhealthy. Check the error below.')
    } catch (caught) {
      setTraceError(errorMessage(caught))
    } finally {
      setTraceBusy(false)
    }
  }

  async function onTraceDefaults() {
    setTraceBusy(true)
    setTraceError(null)
    setTraceMessage(null)
    try {
      const state = await resetAssistanceTrace()
      setTrace(state)
      setTraceDraft({
        enabled: state.enabled,
        content_mode: state.content_mode,
      })
      setTraceMessage('The environment defaults are back in place.')
    } catch (caught) {
      setTraceError(errorMessage(caught))
    } finally {
      setTraceBusy(false)
    }
  }

  return (
    <main className="site-width auth-main">
      <section className="auth-layout" aria-labelledby="entry-title">
        <div className="auth-copy">
          <p className="eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            NorthHag Lego Club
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
                setTraceError(null)
                setTraceMessage(null)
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
            onClick={() => void submitVisitor()}
          >
            {busy === 'visitor' ? 'Opening visitor mode…' : 'Visit as a guest'}
          </button>
          <p className="visitor-note">
            No code needed. Visitor mode opens session boards, games, and
            builds. Avatars, profiles, and saved projects stay with the team.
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
            <h2 id="coach-title">
              {trace ? 'Evaluation capture' : 'Coach sign in'}
            </h2>
            {trace ? (
              <div className="capture-panel">
                <p className="entry-help">
                  Runs are stored on this laptop only. Off is the default:
                  nothing is recorded until a coach turns it on.
                </p>

                <label className="capture-row">
                  <input
                    type="checkbox"
                    checked={traceDraft.enabled}
                    onChange={(event) =>
                      setTraceDraft((draft) => ({
                        ...draft,
                        enabled: event.target.checked,
                        content_mode: event.target.checked
                          ? draft.content_mode
                          : 'none',
                      }))
                    }
                  />
                  <span>
                    <strong>Capture assistance runs</strong>
                    <span className="capture-meta">
                      {trace.enabled_source === 'coach'
                        ? 'Set by coach'
                        : 'Default from environment'}
                    </span>
                  </span>
                </label>

                <label className="capture-row">
                  <input
                    type="checkbox"
                    checked={traceDraft.content_mode === 'redacted'}
                    disabled={!traceDraft.enabled}
                    onChange={(event) =>
                      setTraceDraft((draft) => ({
                        ...draft,
                        content_mode: event.target.checked
                          ? 'redacted'
                          : 'none',
                      }))
                    }
                  />
                  <span>
                    <strong>Also store redacted answer text</strong>
                    <span className="capture-meta">
                      {trace.content_source === 'coach'
                        ? 'Set by coach'
                        : 'Default from environment'}
                      {' · redaction reduces risk, not a guarantee'}
                    </span>
                  </span>
                </label>

                {!trace.settings_ok ? (
                  <p className="error-banner" role="alert">
                    A stored or environment setting is invalid. The safe
                    default is in use; save to replace it.
                  </p>
                ) : null}

                <dl className="capture-health">
                  <div>
                    <dt>State</dt>
                    <dd>
                      {trace.capture.enabled
                        ? trace.capture.healthy
                          ? 'On and healthy'
                          : 'On, writer unhealthy'
                        : 'Off'}
                    </dd>
                  </div>
                  <div>
                    <dt>Written</dt>
                    <dd>{trace.capture.written}</dd>
                  </div>
                  <div>
                    <dt>Dropped</dt>
                    <dd>{trace.capture.dropped}</dd>
                  </div>
                  <div>
                    <dt>Write errors</dt>
                    <dd>{trace.capture.write_errors}</dd>
                  </div>
                  <div>
                    <dt>Last error</dt>
                    <dd>{trace.capture.last_error_class ?? 'none'}</dd>
                  </div>
                  <div>
                    <dt>Retention</dt>
                    <dd>{trace.retention_days} days</dd>
                  </div>
                </dl>

                {traceError ? (
                  <p className="error-banner" role="alert">
                    {traceError}
                  </p>
                ) : null}
                {traceMessage ? (
                  <p className="success-banner" role="status">
                    {traceMessage}
                  </p>
                ) : null}

                <div className="capture-actions">
                  <button
                    className="button button--primary"
                    type="button"
                    disabled={traceBusy}
                    onClick={() => void onTraceSave()}
                  >
                    {traceBusy ? 'Saving…' : 'Save'}
                  </button>
                  <button
                    className="button button--ghost"
                    type="button"
                    disabled={traceBusy}
                    onClick={() => void onTraceDefaults()}
                  >
                    Use defaults
                  </button>
                  {onOpenCoach ? (
                    <button
                      className="button button--quiet"
                      type="button"
                      onClick={onOpenCoach}
                    >
                      Open evaluation →
                    </button>
                  ) : null}
                  {onOpenApprovals ? (
                    <button
                      className="button button--quiet"
                      type="button"
                      onClick={onOpenApprovals}
                    >
                      Approvals →
                    </button>
                  ) : null}
                  {onOpenLogs ? (
                    <button
                      className="button button--quiet"
                      type="button"
                      onClick={onOpenLogs}
                    >
                      Safety log →
                    </button>
                  ) : null}
                  {onOpenPulse ? (
                    <button
                      className="button button--quiet"
                      type="button"
                      onClick={onOpenPulse}
                    >
                      Pulse →
                    </button>
                  ) : null}
                  {onOpenShare ? (
                    <button
                      className="button button--quiet"
                      type="button"
                      onClick={onOpenShare}
                    >
                      Share →
                    </button>
                  ) : null}
                  {onExitCoach ? (
                    <button
                      className="button button--quiet"
                      type="button"
                      onClick={onExitCoach}
                    >
                      Exit coach
                    </button>
                  ) : null}
                </div>

                {urgentOpen > 0 ? (
                  <p className="error-banner" role="alert">
                    {urgentOpen} urgent safety event
                    {urgentOpen === 1 ? '' : 's'} need acknowledgement.
                    {onOpenLogs ? (
                      <button
                        className="button button--danger"
                        type="button"
                        onClick={onOpenLogs}
                      >
                        Review now
                      </button>
                    ) : null}
                  </p>
                ) : null}

                {credentials ? (
                  <form
                    className="credentials-panel"
                    onSubmit={onCredentialsSave}
                  >
                    <h3>Sign-in codes</h3>
                    {credentials.uses_default_pin ? (
                      <p className="error-banner" role="alert">
                        You are still using the default coach PIN. Change it
                        before the laptop goes to a session.
                      </p>
                    ) : null}
                    <p className="capture-meta">
                      Coach PIN:{' '}
                      {credentials.coach_pin_source === 'coach'
                        ? 'set by coach'
                        : 'default from environment'}
                      {' · '}
                      Team code:{' '}
                      {credentials.team_code_source === 'coach'
                        ? 'set by coach'
                        : 'default from environment'}
                    </p>
                    <label className="field">
                      <span>Current coach PIN</span>
                      <input
                        className="input"
                        value={credDraft.current_pin}
                        onChange={(event) =>
                          setCredDraft((draft) => ({
                            ...draft,
                            current_pin: event.target.value,
                          }))
                        }
                        autoComplete="current-password"
                        type="password"
                        required
                      />
                    </label>
                    <label className="field">
                      <span>New team code (leave blank to keep)</span>
                      <input
                        className="input"
                        value={credDraft.team_code}
                        onChange={(event) =>
                          setCredDraft((draft) => ({
                            ...draft,
                            team_code: event.target.value,
                          }))
                        }
                        autoComplete="off"
                        minLength={6}
                        maxLength={32}
                        placeholder="6–32 characters, no spaces"
                      />
                    </label>
                    <label className="field">
                      <span>New coach PIN (leave blank to keep)</span>
                      <input
                        className="input"
                        value={credDraft.coach_pin}
                        onChange={(event) =>
                          setCredDraft((draft) => ({
                            ...draft,
                            coach_pin: event.target.value,
                          }))
                        }
                        autoComplete="new-password"
                        minLength={6}
                        maxLength={32}
                        placeholder="6–32 characters"
                      />
                    </label>
                    <p className="capture-meta">
                      Children sign in with the team code only. Changing it
                      signs out every child session. Changing the coach PIN
                      signs out other coach browsers.
                    </p>
                    {credError ? (
                      <p className="error-banner" role="alert">
                        {credError}
                      </p>
                    ) : null}
                    {credMessage ? (
                      <p className="success-banner" role="status">
                        {credMessage}
                      </p>
                    ) : null}
                    <div className="capture-actions">
                      <button
                        className="button button--primary"
                        type="submit"
                        disabled={credBusy}
                      >
                        {credBusy ? 'Saving…' : 'Change codes'}
                      </button>
                    </div>
                  </form>
                ) : null}
              </div>
            ) : (
              <>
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
              </>
            )}
          </section>
        </div>
      ) : null}
    </main>
  )
}
