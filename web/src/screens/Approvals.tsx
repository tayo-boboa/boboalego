import { useCallback, useEffect, useState } from 'react'
import {
  ApiRequestError,
  approveProject,
  deleteProject,
  getAdminProjects,
  getSources,
  rejectProject,
  setSourcesApproved,
  unpublishProject,
  type AdminProject,
  type SourceRow,
} from '../api'

type ApprovalsProps = {
  onClose: () => void
}

type Tab = 'sources' | 'projects'

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message
  return 'The approval queue could not load. Try again.'
}

export default function Approvals({ onClose }: ApprovalsProps) {
  const [tab, setTab] = useState<Tab>('sources')
  const [sources, setSources] = useState<SourceRow[]>([])
  const [sourceCounts, setSourceCounts] = useState({ pending: 0, approved: 0 })
  const [projects, setProjects] = useState<AdminProject[]>([])
  const [projectStatus, setProjectStatus] = useState<
    'pending' | 'approved' | 'all'
  >('pending')
  const [loading, setLoading] = useState(true)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      if (tab === 'sources') {
        const body = await getSources('pending')
        setSources(body.sources)
        setSourceCounts(body.counts)
      } else {
        const body = await getAdminProjects(projectStatus)
        setProjects(body.projects)
      }
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setLoading(false)
    }
  }, [projectStatus, tab])

  useEffect(() => {
    void load()
  }, [load])

  async function decideSources(ids: string[], approved: boolean) {
    setBusyId(ids.join(','))
    setError(null)
    setNotice(null)
    try {
      const body = await setSourcesApproved(ids, approved)
      setNotice(
        `${approved ? 'Approved' : 'Rejected'} ${body.updated} source chunk${body.updated === 1 ? '' : 's'}. Kids see the change on the next question.`,
      )
      await load()
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusyId(null)
    }
  }

  async function decideProject(
    project: AdminProject,
    action: 'approve' | 'reject' | 'unpublish' | 'delete',
  ) {
    if (
      action === 'delete' &&
      !window.confirm(
        `Delete "${project.title}"? This removes the trace, the media file, and cannot be undone.`,
      )
    ) {
      return
    }
    setBusyId(project.id)
    setError(null)
    setNotice(null)
    try {
      if (action === 'approve') await approveProject(project.id)
      if (action === 'reject') await rejectProject(project.id)
      if (action === 'unpublish') await unpublishProject(project.id)
      if (action === 'delete') await deleteProject(project.id)
      setNotice(`Project ${action === 'delete' ? 'deleted' : `${action}d`}.`)
      await load()
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusyId(null)
    }
  }

  return (
    <main className="site-width coach-main">
      <div className="coach-head">
        <div>
          <p className="eyebrow">Coach</p>
          <h1>Approvals</h1>
          <p className="coach-sub">
            Nothing reaches children until you approve it. Source changes apply
            without re-ingesting.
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
        </div>
      </div>

      <div className="coach-tabs" role="tablist" aria-label="Approval queues">
        <button
          role="tab"
          type="button"
          aria-selected={tab === 'sources'}
          className={tab === 'sources' ? 'is-active' : ''}
          onClick={() => setTab('sources')}
        >
          Sources
          <span className="coach-count">{sourceCounts.pending}</span>
        </button>
        <button
          role="tab"
          type="button"
          aria-selected={tab === 'projects'}
          className={tab === 'projects' ? 'is-active' : ''}
          onClick={() => setTab('projects')}
        >
          Projects
        </button>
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

      {!loading && tab === 'sources' ? (
        sources.length === 0 ? (
          <p className="coach-empty">
            No pending source chunks. Everything indexed is already approved.
          </p>
        ) : (
          <>
            <p className="capture-meta">
              {sourceCounts.pending} pending · {sourceCounts.approved} approved
            </p>
            <div className="approval-list">
              {sources.map((source) => (
                <article className="approval-card" key={source.chunk_id}>
                  <div className="approval-card__top">
                    <strong>{source.doc_id ?? 'source'}</strong>
                    <code className="coach-mono">{source.chunk_id}</code>
                  </div>
                  <p>{source.snippet ?? 'No text preview.'}</p>
                  <p className="capture-meta">
                    Session {source.session || '—'} · visibility{' '}
                    {source.visibility ?? 'coach'}
                  </p>
                  <div className="capture-actions">
                    <button
                      className="button button--primary"
                      type="button"
                      disabled={busyId !== null}
                      onClick={() =>
                        void decideSources([source.chunk_id], true)
                      }
                    >
                      Approve
                    </button>
                    <button
                      className="button button--quiet"
                      type="button"
                      disabled={busyId !== null}
                      onClick={() =>
                        void decideSources([source.chunk_id], false)
                      }
                    >
                      Keep hidden
                    </button>
                  </div>
                </article>
              ))}
            </div>
            <button
              className="button button--quiet"
              type="button"
              disabled={busyId !== null || sources.length === 0}
              onClick={() =>
                void decideSources(
                  sources.map((source) => source.chunk_id),
                  true,
                )
              }
            >
              Approve all shown
            </button>
          </>
        )
      ) : null}

      {!loading && tab === 'projects' ? (
        <>
          <div className="coach-filters">
            <label>
              Status
              <select
                value={projectStatus}
                onChange={(event) =>
                  setProjectStatus(
                    event.target.value as 'pending' | 'approved' | 'all',
                  )
                }
              >
                <option value="pending">Pending</option>
                <option value="approved">Approved</option>
                <option value="all">All</option>
              </select>
            </label>
          </div>
          {projects.length === 0 ? (
            <p className="coach-empty">No projects with that status.</p>
          ) : (
            <div className="approval-list">
              {projects.map((project) => (
                <article className="approval-card" key={project.id}>
                  <div className="approval-card__top">
                    <strong>{project.title}</strong>
                    <span className={`coach-chip coach-chip--${project.status}`}>
                      {project.status}
                    </span>
                  </div>
                  <p>{project.description || 'No description.'}</p>
                  <p className="capture-meta">
                    Session {project.session ?? '—'} ·{' '}
                    <code className="coach-mono">{project.id}</code>
                  </p>
                  <div className="capture-actions">
                    {project.status !== 'approved' ? (
                      <button
                        className="button button--primary"
                        type="button"
                        disabled={busyId !== null}
                        onClick={() => void decideProject(project, 'approve')}
                      >
                        Approve
                      </button>
                    ) : (
                      <button
                        className="button button--quiet"
                        type="button"
                        disabled={busyId !== null}
                        onClick={() => void decideProject(project, 'unpublish')}
                      >
                        Unpublish
                      </button>
                    )}
                    <button
                      className="button button--quiet"
                      type="button"
                      disabled={busyId !== null}
                      onClick={() => void decideProject(project, 'reject')}
                    >
                      Reject
                    </button>
                    <button
                      className="button button--danger"
                      type="button"
                      disabled={busyId !== null}
                      onClick={() => void decideProject(project, 'delete')}
                    >
                      Delete…
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}
        </>
      ) : null}
    </main>
  )
}
