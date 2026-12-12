import { useCallback, useEffect, useState } from 'react'
import { ApiRequestError, getPulse, type Pulse } from '../api'

type PulseProps = {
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

function bytes(value: number | null): string {
  if (value === null) return '—'
  const units = ['B', 'KB', 'MB', 'GB']
  let size = value
  let unit = 0
  while (size >= 1024 && unit < units.length - 1) {
    size /= 1024
    unit += 1
  }
  return `${size.toFixed(unit === 0 ? 0 : 1)} ${units[unit]}`
}

function duration(seconds: number | null): string {
  if (seconds === null) return 'never'
  if (seconds < 120) return `${seconds} s ago`
  if (seconds < 7200) return `${Math.round(seconds / 60)} min ago`
  if (seconds < 172800) return `${Math.round(seconds / 3600)} h ago`
  return `${Math.round(seconds / 86400)} d ago`
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message
  return 'The pulse could not load. Try again.'
}

export default function PulsePanel({ onClose }: PulseProps) {
  const [pulse, setPulse] = useState<Pulse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      setPulse(await getPulse())
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
    const timer = window.setInterval(() => void load(), 60000)
    return () => window.clearInterval(timer)
  }, [load])

  async function copyReport() {
    if (!pulse) return
    try {
      await navigator.clipboard.writeText(JSON.stringify(pulse, null, 2))
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2500)
    } catch {
      setError('Copy failed. Use the report file under data/status/.')
    }
  }

  const capture = pulse?.capture
  const warnings = pulse?.warnings ?? []

  return (
    <main className="site-width coach-main">
      <div className="coach-head">
        <div>
          <p className="eyebrow">Coach</p>
          <h1>System pulse</h1>
          <p className="coach-sub">
            Housekeeping health for this laptop. Local only: nothing is sent
            anywhere.
          </p>
        </div>
        <div className="coach-head__actions">
          <button className="button button--quiet" type="button" onClick={onClose}>
            Workspace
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
            className="button button--quiet"
            type="button"
            onClick={() => void copyReport()}
            disabled={!pulse}
          >
            {copied ? 'Copied' : 'Copy report'}
          </button>
        </div>
      </div>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}
      <p className="sr-only" role="status" aria-live="polite">
        {copied ? 'Report copied to the clipboard.' : ''}
      </p>

      {loading && !pulse ? <p className="coach-empty">Loading…</p> : null}

      {pulse ? (
        <>
          {warnings.length === 0 ? (
            <p className="success-banner" role="status">
              No housekeeping warnings. Generated {pulse.generated_at}.
            </p>
          ) : (
            <div className="pulse-warnings">
              {warnings.map((warning) => (
                <p
                  className={`error-banner pulse-warning pulse-warning--${warning.severity}`}
                  key={warning.code}
                  role={warning.severity === 'urgent' ? 'alert' : 'status'}
                >
                  <strong>{warning.severity}</strong> {warning.message}
                </p>
              ))}
            </div>
          )}

          <dl className="coach-summary pulse-summary">
            <div>
              <dt>Capture</dt>
              <dd>
                {capture?.enabled
                  ? capture.healthy
                    ? 'On · healthy'
                    : 'On · unhealthy'
                  : 'Off'}
              </dd>
            </div>
            <div>
              <dt>Last trace</dt>
              <dd>{duration(capture?.last_write_age_seconds ?? null)}</dd>
            </div>
            <div>
              <dt>Written</dt>
              <dd>
                {capture?.written ?? 0}
                {capture?.deltas.written
                  ? ` (+${capture.deltas.written})`
                  : ''}
              </dd>
            </div>
            <div>
              <dt>Dropped</dt>
              <dd>
                {capture?.dropped ?? 0}
                {capture?.deltas.dropped
                  ? ` (+${capture.deltas.dropped})`
                  : ''}
              </dd>
            </div>
            <div>
              <dt>Urgent safety</dt>
              <dd>{pulse.safety.counts.urgent_unacknowledged}</dd>
            </div>
            <div>
              <dt>Disk free</dt>
              <dd>{bytes(pulse.storage.disk_free_bytes)}</dd>
            </div>
            <div>
              <dt>Eval gate</dt>
              <dd>
                {pulse.evaluation
                  ? pulse.evaluation.passed
                    ? 'Pass'
                    : 'Red'
                  : 'Not run'}
              </dd>
            </div>
          </dl>

          <div className="coach-split">
            <section className="coach-detail">
              <h2>Storage</h2>
              <dl className="coach-facts">
                <div>
                  <dt>Trace DB</dt>
                  <dd>{bytes(pulse.storage.trace_db_bytes)}</dd>
                </div>
                <div>
                  <dt>Trace WAL</dt>
                  <dd>{bytes(pulse.storage.trace_wal_bytes)}</dd>
                </div>
                <div>
                  <dt>Safety log</dt>
                  <dd>{bytes(pulse.storage.safety_db_bytes)}</dd>
                </div>
                <div>
                  <dt>Datasets</dt>
                  <dd>{bytes(pulse.storage.datasets_bytes)}</dd>
                </div>
                <div>
                  <dt>Reports</dt>
                  <dd>{bytes(pulse.storage.reports_bytes)}</dd>
                </div>
                <div>
                  <dt>Last capture</dt>
                  <dd>
                    {capture?.last_write_ms
                      ? when(capture.last_write_ms)
                      : 'never'}
                  </dd>
                </div>
              </dl>
              <h2>Safety, last 24 h</h2>
              <dl className="coach-facts">
                <div>
                  <dt>Urgent</dt>
                  <dd>{pulse.safety.last_24h.urgent}</dd>
                </div>
                <div>
                  <dt>Warn</dt>
                  <dd>{pulse.safety.last_24h.warn}</dd>
                </div>
                <div>
                  <dt>Info</dt>
                  <dd>{pulse.safety.last_24h.info}</dd>
                </div>
              </dl>
            </section>

            <section className="coach-detail">
              <h2>Latest evaluation</h2>
              {pulse.evaluation ? (
                <>
                  <p className="capture-meta">
                    {pulse.evaluation.generated_at ?? 'unknown time'}
                  </p>
                  <p>
                    Gate:{' '}
                    <strong>
                      {pulse.evaluation.passed ? 'passed' : 'failed'}
                    </strong>
                  </p>
                  {pulse.evaluation.failures.length > 0 ? (
                    <p>
                      Failures: {pulse.evaluation.failures.join(', ')}
                    </p>
                  ) : null}
                  {pulse.evaluation.pending.length > 0 ? (
                    <p>Pending: {pulse.evaluation.pending.join(', ')}</p>
                  ) : null}
                  <p className="coach-mono">{pulse.evaluation.path}</p>
                </>
              ) : (
                <p className="coach-empty">
                  No gate report yet. Run `python scripts/eval_golden.py --all
                  --report`.
                </p>
              )}

              <h2>App</h2>
              <dl className="coach-facts">
                <div>
                  <dt>Version</dt>
                  <dd>{pulse.app.version}</dd>
                </div>
                <div>
                  <dt>Python</dt>
                  <dd>{pulse.app.python}</dd>
                </div>
                <div>
                  <dt>Platform</dt>
                  <dd>{pulse.app.platform}</dd>
                </div>
                <div>
                  <dt>Generated</dt>
                  <dd>{pulse.generated_at}</dd>
                </div>
              </dl>
            </section>
          </div>
        </>
      ) : null}
    </main>
  )
}
