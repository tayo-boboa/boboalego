import { useEffect, useState } from 'react'
import {
  ApiRequestError,
  getNotebookPage,
  type NotebookPage,
} from '../api'
import PageReader from './PageReader'

type NotebookProps = {
  sessionNumber: number
  slideNumber: number
  page: number | null
  notepad?: boolean
}

export default function Notebook({
  sessionNumber,
  slideNumber,
  page,
  notepad = false,
}: NotebookProps) {
  const [detail, setDetail] = useState<NotebookPage | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notes, setNotes] = useState('')
  const storageKey =
    page !== null
      ? `bioglow.notebook.${sessionNumber}.${page}`
      : `bioglow.notepad.${sessionNumber}.${slideNumber}`

  useEffect(() => {
    if (page === null) {
      setDetail(null)
      setError(null)
      return
    }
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

  const showPage = page !== null && detail !== null
  const showWriter = page === null || detail !== null
  const heading = page !== null ? `Page ${page}` : 'Notepad'

  return (
    <section className="notebook-panel" aria-labelledby="notebook-title">
      <div className="notebook-copy">
        <p className="eyebrow">Engineering notebook</p>
        <h2 id="notebook-title">
          <span className="notebook-emoji" aria-hidden="true">
            ✏️
          </span>{' '}
          {heading}
        </h2>
        <p className="lede">
          {page !== null
            ? 'Look at the page, then type your own notes on the ruled lines. Your draft stays on this device.'
            : 'Capture your ideas, questions, or plan here. Your draft stays on this device.'}
        </p>
      </div>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {showPage || showWriter ? (
        <div
          className={`notebook-layout ${
            showPage ? '' : 'notebook-layout--notes'
          }`}
        >
          {showPage ? (
            <figure className="notebook-page">
              <PageReader
                src={detail.image_url}
                alt={`Engineering notebook page ${detail.page}`}
              />
              <figcaption>{detail.title}</figcaption>
            </figure>
          ) : null}
          {showWriter ? (
            <div className="notebook-writer">
              <label className="field" htmlFor="notebook-notes">
                <span>{notepad && !showPage ? 'Notepad' : 'Type your notes'}</span>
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
                {notes.trim().length} characters ·{' '}
                {notes.split(/\s+/).filter(Boolean).length} words
              </p>
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  )
}
