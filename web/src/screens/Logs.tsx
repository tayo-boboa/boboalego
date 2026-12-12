import { useCallback, useEffect, useState } from 'react'
import {
  ApiRequestError,
  acknowledgeSafetyEvent,
  acknowledgeUrgentSafety,
  getSafetyEvents,
  type SafetyEvent,
  type SafetyEvents,
} from '../api'

type LogsProps = {
  onClose: () => void
}

function when(ms: number): string {
  return new Date(ms).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message
  return 'The safety log could not load. Try again.'
}

export default function Logs({ onClose }: LogsProps) {
  const [severity, setSeverity] = useState<'' | 'info' | 'warn' | 'urgent'>('')
  const [openOnly, setOpenOnly] = useState(false)
  const [body, setBody] = useState<SafetyEvents | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setBody(
        await getSafetyEvents({
          severity: severity || undefined,
          acknowledged: openOnly ? false : undefined,
          limit: 200,
        }),
      )
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setLoading(false)
    }
  }, [openOnly, severity])

  useEffect(() => {
    void load()
  }, [load])

  useEffect(() => {
    const timer = window.setInterval(() => void load(), 15000)
    return () => window.clearInterval(timer)
  }, [load])

  async function acknowledge(event: SafetyEvent) {
    setError(null)
    try {
      await acknowledgeSafetyEvent(event.event_id)
      await load()
    } catch (caught) {
      setError(errorMessage(caught))
    }
  }

  async function clearUrgent() {
    setError(null)
    setNotice(null)
    try {
      const count = await acknowledgeUrgentSafety()
      setNotice(`Acknowledged ${count} urgent event${count === 1 ? '' : 's'}.`)
      await load()
    } catch (caught) {
      setError(errorMessage(caught))
    }
  }

  const events = body?.events ?? []
  const counts = body?.counts

  return (
    <main className="site-width coach-main">
      <div className="coach-head">
        <div>
          <p className="eyebrow">Coach</p>
          <h1>Safety log</h1>
          <p className="coach-sub">
            Blocked messages by severity. No message text is stored here, so the
            log is safe even while capture is off.
          </p>
        </div>
        <div className="coach-head__actions">
          <button className="button button--quiet" type="button" onClick={onClose}>
            Back to entry
          </button>
          <button
            className="button button--quiet"
            type="button"
            onClick={() => void load()}
            disabled={loading}
          >
            Refresh
          </button>
          <button
            className="button button--danger"
            type="button"
            onClick={() => void clearUrgent()}
            disabled={!counts?.urgent_unacknowledged}
          >
            Acknowledge urgent
          </button>
        </div>
      </div>

      <dl className="coach-summary" aria-label="Event counts">
        <div>
          <dt>Total</dt>
          <dd>{counts?.total ?? 0}</dd>
        </div>
        <div>
          <dt>Open</dt>
          <dd>{counts?.unacknowledged ?? 0}</dd>
        </div>
        <div>
          <dt>Urgent open</dt>
          <dd>{counts?.urgent_unacknowledged ?? 0}</dd>
        </div>
      </dl>

      <div className="coach-filters">
        <label>
          Severity
          <select
            value={severity}
            onChange={(event) =>
              setSeverity(
                event.target.value as '' | 'info' | 'warn' | 'urgent',
              )
            }
          >
            <option value="">All severities</option>
            <option value="urgent">Urgent</option>
            <option value="warn">Warn</option>
            <option value="info">Info</option>
          </select>
        </label>
        <label className="approval-check">
          <input
            type="checkbox"
            checked={openOnly}
            onChange={(event) => setOpenOnly(event.target.checked)}
          />
          Open only
        </label>
      </div>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}
      {notice ? (
        <p className="success-banner" role="status">
          {notice}
        </p>
      ) : null}

      {loading ? <p className="coach-empty">Loading…</p> : null}
      {!loading && events.length === 0 ? (
        <p className="coach-empty">
          No safety events in the retention window (90 days).
        </p>
      ) : null}

      {events.length > 0 ? (
        <div className="coach-table-wrap">
          <table>
            <caption>Newest first</caption>
            <thead>
              <tr>
                <th scope="col">When</th>
                <th scope="col">Severity</th>
                <th scope="col">Category</th>
                <th scope="col">Harness</th>
                <th scope="col">Run</th>
                <th scope="col">Action</th>
              </tr>
            </thead>
            <tbody>
              {events.map((event) => (
                <tr key={event.event_id}>
                  <td>{when(event.created_at_ms)}</td>
                  <td>
                    <span className={`coach-chip coach-chip--${event.severity}`}>
                      {event.severity}
                    </span>
                  </td>
                  <td>{event.category}</td>
                  <td>{event.harness_id ?? '—'}</td>
                  <td className="coach-mono">
                    {event.run_id ?? 'capture off'}
                  </td>
                  <td>
                    {event.acknowledged_at_ms ? (
                      <span className="capture-meta">
                        acknowledged
                      </span>
                    ) : (
                      <button
                        className="button button--quiet"
                        type="button"
                        onClick={() => void acknowledge(event)}
                      >
                        Acknowledge
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </main>
  )
}
