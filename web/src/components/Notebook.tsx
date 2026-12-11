import { useEffect, useState } from 'react'
import {
  ApiRequestError,
  getNotebookPage,
  type NotebookPage,
} from '../api'
import PageReader from './PageReader'

type NotebookProps = {
  sessionNumber: number
  page: number
}

export default function Notebook({ sessionNumber, page }: NotebookProps) {
  const [detail, setDetail] = useState<NotebookPage | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notes, setNotes] = useState('')
  const storageKey = `bioglow.notebook.${sessionNumber}.${page}`

  useEffect(() => {
    let cancelled = false
    setDetail(null)
    setError(null)
    getNotebookPage(page)
      .then((item) => {
        if (!cancelled) {
          setDetail(item)
        }
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(
            caught instanceof ApiRequestError
              ? caught.message
              : 'That notebook page could not load.',
          )
        }
      })
    return () => {
      cancelled = true
    }
  }, [page])

  useEffect(() => {
    setNotes(localStorage.getItem(storageKey) ?? '')
  }, [storageKey])

  function updateNotes(value: string) {
    setNotes(value)
    localStorage.setItem(storageKey, value)
  }

  return (
    <section className="notebook-panel" aria-labelledby="notebook-title">
      <div className="notebook-copy">
        <p className="eyebrow">Engineering notebook</p>
        <h2 id="notebook-title">
          <span className="notebook-emoji" aria-hidden="true">
            ✏️
          </span>{' '}
          Page {page}
        </h2>
        <p className="lede">
          Look at the page, then type your own notes on the ruled lines. Your
          draft stays on this device.
        </p>
      </div>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {detail ? (
        <div className="notebook-layout">
          <figure className="notebook-page">
            <PageReader
              src={detail.image_url}
              alt={`Engineering notebook page ${detail.page}`}
            />
            <figcaption>{detail.title}</figcaption>
          </figure>
          <div className="notebook-writer">
            <label className="field" htmlFor="notebook-notes">
              <span>Type your notes</span>
            </label>
            <textarea
              id="notebook-notes"
              className="notebook-lines"
              value={notes}
              onChange={(event) => updateNotes(event.target.value)}
              placeholder="Write or type what you notice…"
              rows={12}
              spellCheck
            />
            <p className="notebook-count">
              {notes.trim().length} characters · {notes.split(/\s+/).filter(Boolean).length}{' '}
              words
            </p>
          </div>
        </div>
      ) : null}
    </section>
  )
}
