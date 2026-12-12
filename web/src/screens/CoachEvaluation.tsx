import { useCallback, useEffect, useRef, useState } from 'react'
import PushToTalkButton from '../components/PushToTalkButton'
import {
  ApiRequestError,
  deleteCoachTrace,
  deleteCoachTraces,
  getAssistanceTrace,
  getCoachTrace,
  getCoachTraces,
  getSafetyEvents,
  saveAssistanceTrace,
  saveCoachReview,
  type AssistanceTraceState,
  type CoachRun,
  type CoachTraceDetail,
  type CoachTraceFilters,
  type CoachTraceList,
} from '../api'

type Tab = 'queue' | 'all'

type CoachEvaluationProps = {
  onClose: () => void
  onOpenApprovals?: () => void
  onOpenLogs?: () => void
  onOpenPulse?: () => void
  onOpenShare?: () => void
}

const HARNESSES: { value: string; label: string }[] = [
  { value: 'slide-helper', label: 'Slide helper' },
  { value: 'build-helper', label: 'Build helper' },
  { value: 'ask', label: 'Ask' },
  { value: 'project-recall', label: 'Project recall' },
  { value: 'game-lab', label: 'Game Lab' },
]

const REASONS = [
  'grounding',
  'citation',
  'scope',
  'tone',
  'verbosity',
  'stale-content',
  'other',
]

function when(ms: number): string {
  return new Date(ms).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function harnessLabel(run: CoachRun): string {
  return `${run.harness_id} · ${run.harness_phase}`
}

function reviewLabel(run: CoachRun): string {
  const state = run.review_state ?? 'none'
  if (state === 'queued') return 'Queued'
  if (state === 'reviewed') return 'Reviewed'
  if (state === 'skipped') return 'Skipped'
  return 'Not queued'
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'The evaluation workspace could not load. Try again.'
}

export default function CoachEvaluation({
  onClose,
  onOpenApprovals,
  onOpenLogs,
  onOpenPulse,
  onOpenShare,
}: CoachEvaluationProps) {
  const [tab, setTab] = useState<Tab>('queue')
  const [filters, setFilters] = useState<CoachTraceFilters>({})
  const [list, setList] = useState<CoachTraceList | null>(null)
  const [cursor, setCursor] = useState<string | null>(null)
  const [detail, setDetail] = useState<CoachTraceDetail | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [showLater, setShowLater] = useState(false)
  const [reviewDraft, setReviewDraft] = useState<{
    accuracy: number | null
    relevancy: number | null
    reason: string | null
    note: string
  }>({ accuracy: null, relevancy: null, reason: null, note: '' })
  const [micError, setMicError] = useState<string | null>(null)
  const [confirmDelete, setConfirmDelete] = useState<
    | { kind: 'run'; runId: string }
    | { kind: 'filter' }
    | { kind: 'all' }
    | null
  >(null)
  const [confirmText, setConfirmText] = useState('')
  const dialogRef = useRef<HTMLDialogElement>(null)
  const [capture, setCapture] = useState<AssistanceTraceState | null>(null)
  const [captureBusy, setCaptureBusy] = useState(false)
  const [urgent, setUrgent] = useState(0)

  useEffect(() => {
    let cancelled = false
    getAssistanceTrace()
      .then((state) => {
        if (!cancelled) setCapture(state)
      })
      .catch(() => {
        if (!cancelled) setCapture(null)
      })
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    const poll = () => {
      getSafetyEvents({ acknowledged: false, limit: 1 })
        .then((body) => {
          if (!cancelled) {
            setUrgent(body.counts.urgent_unacknowledged)
          }
        })
        .catch(() => {})
    }
    poll()
    const timer = window.setInterval(poll, 15000)
    return () => {
      cancelled = true
      window.clearInterval(timer)
    }
  }, [])

  async function toggleCapture() {
    if (!capture || captureBusy) return
    setCaptureBusy(true)
    setError(null)
    try {
      const next = await saveAssistanceTrace({
        enabled: !capture.enabled,
      })
      setCapture(next)
      setNotice(
        next.enabled
          ? 'Capture is on. New answers now show thumbs to children.'
          : 'Capture is off. No new runs are recorded and thumbs are hidden.',
      )
      await load(null)
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setCaptureBusy(false)
    }
  }

  const load = useCallback(
    async (nextCursor: string | null = null) => {
      setLoading(true)
      setError(null)
      try {
        const body = await getCoachTraces({
          view: tab,
          filters,
          cursor: nextCursor,
        })
        setList(body)
        setCursor(nextCursor)
        if (!nextCursor) {
          const first = body.runs[0]?.run_id ?? null
          if (!first) {
            setSelected(null)
            setDetail(null)
          } else if (!body.runs.some((run) => run.run_id === selected)) {
            setSelected(first)
          }
        }
      } catch (caught) {
        setError(errorMessage(caught))
      } finally {
        setLoading(false)
      }
    },
    [filters, selected, tab],
  )

  useEffect(() => {
    void load(null)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, filters])

  useEffect(() => {
    if (!selected) {
      setDetail(null)
      return
    }
    let cancelled = false
    getCoachTrace(selected)
      .then((body) => {
        if (cancelled) return
        setDetail(body)
        const coach = body.reviews.find(
          (review) => review.reviewer_kind === 'coach',
        )
        setReviewDraft({
          accuracy: coach?.accuracy ?? null,
          relevancy: coach?.relevancy ?? null,
          reason: coach?.reason ?? null,
          note: coach?.note ?? '',
        })
      })
      .catch((caught) => {
        if (!cancelled) setError(errorMessage(caught))
      })
    return () => {
      cancelled = true
    }
  }, [selected])

  function openConfirm(
    kind: 'run' | 'filter' | 'all',
    runId?: string,
  ) {
    setConfirmText('')
    setConfirmDelete(kind === 'run' ? { kind, runId: runId ?? '' } : { kind })
    setShowLater(true)
  }

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    if (showLater && !dialog.open) {
      dialog.showModal()
    }
    if (!showLater && dialog.open) {
      dialog.close()
    }
  }, [showLater])

  async function confirmDeleteNow() {
    if (!confirmDelete) return
    setBusy(true)
    setError(null)
    try {
      if (confirmDelete.kind === 'run') {
        const body = await deleteCoachTrace(confirmDelete.runId)
        setNotice(
          `Deleted ${body.deleted.runs} run, ${body.deleted.feedback} votes, ${body.deleted.reviews} reviews.`,
        )
      } else {
        const body = await deleteCoachTraces({
          scope: confirmDelete.kind === 'all' ? 'all' : 'filter',
          filters: confirmDelete.kind === 'filter' ? filters : undefined,
          confirm: confirmDelete.kind === 'all' ? confirmText : undefined,
        })
        setNotice(
          `Deleted ${body.deleted.runs} runs, ${body.deleted.feedback} votes, ${body.deleted.reviews} reviews.`,
        )
      }
      setSelected(null)
      setDetail(null)
      setShowLater(false)
      await load(null)
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }

  async function saveReview(action: 'save' | 'skip') {
    if (!selected) return
    if (action === 'skip' && !reviewDraft.reason) {
      setError('Pick a reason before skipping.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      const body = await saveCoachReview(selected, {
        action,
        accuracy: action === 'save' ? reviewDraft.accuracy : null,
        relevancy: action === 'save' ? reviewDraft.relevancy : null,
        reason: reviewDraft.reason,
        note: reviewDraft.note.trim() || null,
      })
      setNotice(
        body.review_state === 'reviewed'
          ? 'Review saved.'
          : 'Run skipped and still available in All runs.',
      )
      const refreshed = await getCoachTrace(selected)
      setDetail(refreshed)
      await load(cursor)
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }

  function nextInQueue() {
    if (!list) return
    const index = list.runs.findIndex((run) => run.run_id === selected)
    const next = list.runs[index + 1]
    if (next) {
      setSelected(next.run_id)
    } else {
      setNotice('End of this page. Load more or refresh.')
    }
  }

  function setFilter(key: keyof CoachTraceFilters, value: string) {
    setFilters((current) => ({
      ...current,
      [key]: value || undefined,
    }))
  }

  const summary = list?.summary
  const runs = list?.runs ?? []

  return (
    <main className="site-width coach-main">
      <div className="coach-head">
        <div>
          <p className="eyebrow">Coach</p>
          <h1>Evaluation workspace</h1>
          <p className="coach-sub">
            Runs are local to this laptop. Retention applies to every query.
          </p>
        </div>
        <div className="coach-head__actions">
          {capture ? (
            <span
              className={`coach-capture coach-capture--${
                capture.enabled ? 'on' : 'off'
              }`}
              role="status"
            >
              <span
                className="coach-capture__dot"
                aria-hidden="true"
              />
              Capture {capture.enabled ? 'on' : 'off'}
            </span>
          ) : null}
          {capture ? (
            <button
              className={
                capture.enabled
                  ? 'button button--quiet'
                  : 'button button--primary'
              }
              type="button"
              onClick={() => void toggleCapture()}
              disabled={captureBusy}
            >
              {captureBusy
                ? 'Saving…'
                : capture.enabled
                  ? 'Turn capture off'
                  : 'Turn capture on'}
            </button>
          ) : null}
          {onOpenApprovals ? (
            <button
              className="button button--quiet"
              type="button"
              onClick={onOpenApprovals}
            >
              Approvals
            </button>
          ) : null}
          {onOpenLogs ? (
            <button
              className="button button--quiet"
              type="button"
              onClick={onOpenLogs}
            >
              Safety log
              {urgent > 0 ? (
                <span className="coach-count">{urgent}</span>
              ) : null}
            </button>
          ) : null}
          {onOpenPulse ? (
            <button
              className="button button--quiet"
              type="button"
              onClick={onOpenPulse}
            >
              Pulse
            </button>
          ) : null}
          {onOpenShare ? (
            <button
              className="button button--quiet"
              type="button"
              onClick={onOpenShare}
            >
              Share
            </button>
          ) : null}
          <button className="button button--quiet" type="button" onClick={onClose}>
            Exit coach
          </button>
          <button
            className="button button--quiet"
            type="button"
            onClick={() => void load(cursor)}
            disabled={loading}
          >
            Refresh
          </button>
          <button
            className="button button--quiet"
            type="button"
            onClick={() => openConfirm('all')}
          >
            Delete all traces…
          </button>
        </div>
      </div>

      {urgent > 0 ? (
        <div className="coach-off-banner coach-off-banner--warn" role="alert">
          <strong>
            {urgent} urgent safety event{urgent === 1 ? '' : 's'} open.
          </strong>{' '}
          Open the safety log and acknowledge them.
        </div>
      ) : null}

      {capture && !capture.enabled ? (
        <div className="coach-off-banner" role="status">
          <strong>Capture is off.</strong> New answers are not recorded, they
          carry no request ID, and children do not see thumbs. Existing traces
          stay readable and exportable. Use <em>Turn capture on</em> above to
          start recording — the same switch lives in the Entry coach panel.
        </div>
      ) : null}

      {capture && capture.enabled && !capture.capture.healthy ? (
        <div className="coach-off-banner coach-off-banner--warn" role="alert">
          <strong>Capture is on but the writer is unhealthy.</strong>{' '}
          {capture.capture.last_error_class ?? 'unknown error'}. Assistance
          still works; toggle capture off and on to reset the circuit, then
          check the runbook.
        </div>
      ) : null}

      <div className="coach-tabs" role="tablist" aria-label="Trace views">
        <button
          role="tab"
          type="button"
          aria-selected={tab === 'queue'}
          className={tab === 'queue' ? 'is-active' : ''}
          onClick={() => setTab('queue')}
        >
          Review queue
          {list ? <span className="coach-count">{list.queue_depth}</span> : null}
        </button>
        <button
          role="tab"
          type="button"
          aria-selected={tab === 'all'}
          className={tab === 'all' ? 'is-active' : ''}
          onClick={() => setTab('all')}
        >
          All runs
        </button>
        <span className="coach-cap">
          {list
            ? `${list.weekly_cap.reviewed}/${list.weekly_cap.limit} reviews this week`
            : ''}
        </span>
      </div>

      <div className="coach-filters">
        <label>
          Harness
          <select
            value={filters.harness ?? ''}
            onChange={(event) => setFilter('harness', event.target.value)}
          >
            <option value="">All harnesses</option>
            {HARNESSES.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Status
          <select
            value={filters.status ?? ''}
            onChange={(event) => setFilter('status', event.target.value)}
          >
            <option value="">All statuses</option>
            <option value="answered">Answered</option>
            <option value="candidates">Candidates</option>
            <option value="refused">Refused</option>
            <option value="error">Error</option>
          </select>
        </label>
        <label>
          Thumbs
          <select
            value={filters.thumbs ?? ''}
            onChange={(event) => setFilter('thumbs', event.target.value)}
          >
            <option value="">All thumbs</option>
            <option value="up">Up</option>
            <option value="down">Down</option>
            <option value="none">No vote</option>
          </select>
        </label>
        <label>
          Review
          <select
            value={filters.review ?? ''}
            onChange={(event) => setFilter('review', event.target.value)}
          >
            <option value="">All reviews</option>
            <option value="queued">Queued</option>
            <option value="reviewed">Reviewed</option>
            <option value="skipped">Skipped</option>
            <option value="none">Not queued</option>
          </select>
        </label>
        {tab === 'all' ? (
          <button
            className="button button--quiet"
            type="button"
            onClick={() => openConfirm('filter')}
          >
            Delete filtered…
          </button>
        ) : null}
      </div>

      {summary ? (
        <dl className="coach-summary" aria-label="Summary for the current filter">
          <div>
            <dt>Runs</dt>
            <dd>{summary.runs}</dd>
          </div>
          <div>
            <dt>p50</dt>
            <dd>{summary.latency_ms.p50 ?? '—'} ms</dd>
          </div>
          <div>
            <dt>p95</dt>
            <dd>{summary.latency_ms.p95 ?? '—'} ms</dd>
          </div>
          <div>
            <dt>p99</dt>
            <dd>{summary.latency_ms.p99 ?? '—'} ms</dd>
          </div>
          <div>
            <dt>Errors</dt>
            <dd>{summary.errors}</dd>
          </div>
          <div>
            <dt>Fallbacks</dt>
            <dd>{summary.fallbacks}</dd>
          </div>
          <div>
            <dt>Up / down</dt>
            <dd>
              {summary.thumbs_up} / {summary.thumbs_down}
            </dd>
          </div>
        </dl>
      ) : null}

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}
      <p className="sr-only" role="status" aria-live="polite">
        {notice}
      </p>
      {notice ? <p className="success-banner">{notice}</p> : null}

      <div className="coach-split">
        <section aria-label={tab === 'queue' ? 'Review queue' : 'All runs'}>
          {loading ? <p className="coach-empty">Loading runs…</p> : null}
          {!loading && runs.length === 0 ? (
            <p className="coach-empty">
              Nothing matches this filter. {tab === 'queue'
                ? 'New flagged runs show up here after the next assistance call.'
                : ''}
            </p>
          ) : null}

          {tab === 'queue' ? (
            <div className="coach-queue">
              {runs.map((run) => (
                <button
                  key={run.run_id}
                  type="button"
                  className="queue-card"
                  data-selected={run.run_id === selected}
                  onClick={() => setSelected(run.run_id)}
                >
                  <span className="queue-card__top">
                    <span className={`coach-chip coach-chip--${run.status}`}>
                      {run.status}
                    </span>
                    {run.thumb ? (
                      <span className={`coach-chip coach-chip--${run.thumb}`}>
                        {run.thumb === 'up' ? 'Up' : 'Down'}
                      </span>
                    ) : null}
                    {run.fallback_reason ? (
                      <span className="coach-chip coach-chip--queued">
                        {run.fallback_reason}
                      </span>
                    ) : null}
                  </span>
                  <strong>{harnessLabel(run)}</strong>
                  <span className="queue-card__meta">
                    {when(run.created_at_ms)} · {run.latency_ms} ms ·{' '}
                    {reviewLabel(run)}
                  </span>
                </button>
              ))}
            </div>
          ) : (
            <div className="coach-table-wrap">
              <table>
                <caption>All runs, newest first</caption>
                <thead>
                  <tr>
                    <th scope="col">When</th>
                    <th scope="col">Harness</th>
                    <th scope="col">Status</th>
                    <th scope="col">Thumb</th>
                    <th scope="col">Latency</th>
                    <th scope="col">Review</th>
                  </tr>
                </thead>
                <tbody>
                  {runs.map((run) => (
                    <tr
                      key={run.run_id}
                      data-selected={run.run_id === selected}
                    >
                      <td>
                        <button
                          type="button"
                          className="coach-row-button"
                          onClick={() => setSelected(run.run_id)}
                        >
                          {when(run.created_at_ms)}
                        </button>
                      </td>
                      <td>{harnessLabel(run)}</td>
                      <td>{run.status}</td>
                      <td>{run.thumb ?? '—'}</td>
                      <td>{run.latency_ms} ms</td>
                      <td>{reviewLabel(run)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {list?.next_cursor ? (
            <button
              className="button button--quiet coach-more"
              type="button"
              onClick={() => void load(list.next_cursor)}
              disabled={loading}
            >
              Load next page
            </button>
          ) : null}
        </section>

        <section className="coach-detail" aria-label="Run detail">
          {detail ? (
            <>
              <div className="coach-detail__head">
                <div>
                  <p className="eyebrow">{harnessLabel(detail)}</p>
                  <h2>{detail.status}</h2>
                  <p className="coach-mono">{detail.run_id}</p>
                </div>
                <button
                  className="button button--danger"
                  type="button"
                  onClick={() => openConfirm('run', detail.run_id)}
                >
                  Delete this run…
                </button>
              </div>

              <dl className="coach-facts">
                <div>
                  <dt>When</dt>
                  <dd>{when(detail.created_at_ms)}</dd>
                </div>
                <div>
                  <dt>Version</dt>
                  <dd className="coach-mono">{detail.harness_version}</dd>
                </div>
                <div>
                  <dt>Code</dt>
                  <dd className="coach-mono">{detail.code_revision}</dd>
                </div>
                <div>
                  <dt>Content</dt>
                  <dd className="coach-mono">{detail.content_version}</dd>
                </div>
                <div>
                  <dt>Latency</dt>
                  <dd>{detail.latency_ms} ms</dd>
                </div>
                <div>
                  <dt>Fallback</dt>
                  <dd>{detail.fallback_reason ?? 'none'}</dd>
                </div>
                <div>
                  <dt>Provider</dt>
                  <dd>{detail.provider ?? 'deterministic'}</dd>
                </div>
                <div>
                  <dt>Model</dt>
                  <dd>{detail.model ?? '—'}</dd>
                </div>
                <div>
                  <dt>Audience</dt>
                  <dd>
                    {detail.audience ?? '—'} · {detail.age_mode ?? '—'}
                  </dd>
                </div>
                <div>
                  <dt>Plan</dt>
                  <dd>
                    {detail.plan_id
                      ? `${detail.plan_id} v${detail.plan_version ?? '?'}`
                      : '—'}
                  </dd>
                </div>
                <div>
                  <dt>Child thumb</dt>
                  <dd>
                    {detail.feedback.length
                      ? detail.feedback[0].value
                      : 'No vote'}
                  </dd>
                </div>
                <div>
                  <dt>Safety</dt>
                  <dd>{detail.safety_category ?? 'none'}</dd>
                </div>
              </dl>

              <div className="coach-child-note">
                <h3>Child feedback</h3>
                <p>
                  <strong>
                    {detail.feedback.length
                      ? detail.feedback[0].value === 'up'
                        ? '👍 Helped me'
                        : '👎 Not quite'
                      : 'No vote'}
                  </strong>
                </p>
                {detail.feedback.find((item) => item.note)?.note ? (
                  <p className="coach-child-note__text">
                    “{detail.feedback.find((item) => item.note)?.note}”
                  </p>
                ) : (
                  <p className="capture-meta">
                    No written note with this vote.
                  </p>
                )}
              </div>

              <div className="coach-preview">
                <h3>Redacted preview</h3>
                {detail.content ? (
                  <>
                    <p className="coach-preview__label">Input</p>
                    <p>{detail.content.input ?? '—'}</p>
                    <p className="coach-preview__label">Output</p>
                    <p>{detail.content.output ?? '—'}</p>
                  </>
                ) : (
                  <p>
                    Text not captured. Only lengths and hashes are stored.
                  </p>
                )}
              </div>

              <form
                className="coach-review"
                onSubmit={(event) => {
                  event.preventDefault()
                  void saveReview('save')
                }}
              >
                <h3>Review</h3>
                <div className="coach-review__row">
                  <label>
                    Accuracy
                    <select
                      value={reviewDraft.accuracy ?? ''}
                      onChange={(event) =>
                        setReviewDraft((current) => ({
                          ...current,
                          accuracy:
                            event.target.value === ''
                              ? null
                              : Number(event.target.value),
                        }))
                      }
                    >
                      <option value="">—</option>
                      <option value="2">2 · correct and grounded</option>
                      <option value="1">1 · partial or uncited</option>
                      <option value="0">0 · wrong or unsafe</option>
                    </select>
                  </label>
                  <label>
                    Relevancy
                    <select
                      value={reviewDraft.relevancy ?? ''}
                      onChange={(event) =>
                        setReviewDraft((current) => ({
                          ...current,
                          relevancy:
                            event.target.value === ''
                              ? null
                              : Number(event.target.value),
                        }))
                      }
                    >
                      <option value="">—</option>
                      <option value="2">2 · answers the question</option>
                      <option value="1">1 · partial or drifting</option>
                      <option value="0">0 · different question</option>
                    </select>
                  </label>
                  <label>
                    Reason
                    <select
                      value={reviewDraft.reason ?? ''}
                      onChange={(event) =>
                        setReviewDraft((current) => ({
                          ...current,
                          reason: event.target.value || null,
                        }))
                      }
                    >
                      <option value="">—</option>
                      {REASONS.map((reason) => (
                        <option key={reason} value={reason}>
                          {reason}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>
                <label className="coach-review__note">
                  Coach note (optional, local only)
                  <textarea
                    value={reviewDraft.note}
                    maxLength={2000}
                    rows={3}
                    placeholder="What should change, in your words? Do not include a child's name."
                    onChange={(event) =>
                      setReviewDraft((current) => ({
                        ...current,
                        note: event.target.value,
                      }))
                    }
                  />
                </label>
                <div className="coach-review__microw">
                  <PushToTalkButton
                    onTranscript={(text) =>
                      setReviewDraft((current) => ({
                        ...current,
                        note: `${current.note}${current.note ? ' ' : ''}${text}`,
                      }))
                    }
                    onError={setMicError}
                    disabled={busy}
                    label="Hold to speak your note"
                  />
                  <span className="capture-meta">
                    Voice fills the note using this browser's speech
                    recognition.
                  </span>
                </div>
                {micError ? (
                  <p className="assistant-mic-note" role="alert">
                    {micError}
                  </p>
                ) : null}
                <div className="coach-review__actions">
                  <button
                    className="button button--primary"
                    type="submit"
                    disabled={busy}
                  >
                    Save review
                  </button>
                  <button
                    className="button button--quiet"
                    type="button"
                    disabled={busy}
                    onClick={() => void saveReview('skip')}
                  >
                    Skip
                  </button>
                  <button
                    className="button button--quiet"
                    type="button"
                    disabled={busy}
                    onClick={nextInQueue}
                  >
                    Next in queue
                  </button>
                </div>
                {detail.reviews.some((r) => r.reviewer_kind === 'judge') ? (
                  <p className="coach-judge-note">
                    A judge pre-filled this run. Confirming writes a coach
                    label.
                  </p>
                ) : null}
              </form>
            </>
          ) : (
            <p className="coach-empty">
              Select a run to see its evidence, performance, and review.
            </p>
          )}
        </section>
      </div>

      <dialog ref={dialogRef} className="coach-dialog">
        <h2>
          {confirmDelete?.kind === 'all'
            ? 'Delete every trace?'
            : confirmDelete?.kind === 'filter'
              ? 'Delete filtered runs?'
              : 'Delete this run?'}
        </h2>
        <p>
          {confirmDelete?.kind === 'all'
            ? 'This removes all runs, votes, and reviews. It cannot be undone.'
            : confirmDelete?.kind === 'filter'
              ? `This removes ${summary?.runs ?? 0} runs that match the current filter, with their votes and reviews. It cannot be undone.`
              : 'This removes the run, its votes, and its reviews. It cannot be undone.'}
        </p>
        {confirmDelete?.kind === 'all' ? (
          <label className="field">
            <span>Type DELETE to confirm</span>
            <input
              className="input"
              value={confirmText}
              onChange={(event) => setConfirmText(event.target.value)}
              autoComplete="off"
            />
          </label>
        ) : null}
        <div className="coach-review__actions">
          <button
            className="button button--danger"
            type="button"
            disabled={
              busy ||
              (confirmDelete?.kind === 'all' && confirmText !== 'DELETE')
            }
            onClick={() => void confirmDeleteNow()}
          >
            {busy ? 'Deleting…' : 'Delete'}
          </button>
          <button
            className="button button--quiet"
            type="button"
            onClick={() => setShowLater(false)}
          >
            Cancel
          </button>
        </div>
      </dialog>
    </main>
  )
}
