import { useId, useState } from 'react'
import {
  clearFeedback,
  saveFeedback,
  type FeedbackValue,
} from '../api'
import PushToTalkButton from './PushToTalkButton'

type ThumbFeedbackProps = {
  requestId?: string | null
  className?: string
}

/** Thumbs plus an optional short note for evaluation (ADR-0027). */
export default function ThumbFeedback({
  requestId,
  className,
}: ThumbFeedbackProps) {
  const [vote, setVote] = useState<FeedbackValue | null>(null)
  const [busy, setBusy] = useState(false)
  const [noteOpen, setNoteOpen] = useState(false)
  const [noteDraft, setNoteDraft] = useState('')
  const [savedNote, setSavedNote] = useState<string | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [micError, setMicError] = useState<string | null>(null)
  const helpId = useId()

  if (!requestId) {
    return null
  }
  const id = requestId

  async function choose(next: FeedbackValue) {
    if (busy) return
    const previous = vote
    const target = previous === next ? null : next
    setVote(target)
    setBusy(true)
    setMessage(null)
    if (target === null) {
      setNoteOpen(false)
      setNoteDraft('')
      setSavedNote(null)
    }
    try {
      if (target === null) {
        await clearFeedback(id)
        setMessage('Feedback cleared.')
      } else {
        const body = await saveFeedback(id, target)
        setSavedNote(body.note)
        setMessage('Thanks — this helps your coach.')
      }
    } catch {
      setVote(previous)
      setMessage('That did not save. Try again?')
    } finally {
      setBusy(false)
    }
  }

  async function saveNote() {
    if (!vote || busy) return
    const trimmed = noteDraft.trim()
    setBusy(true)
    setMessage(null)
    setMicError(null)
    try {
      const body = await saveFeedback(id, vote, trimmed)
      setSavedNote(body.note)
      setNoteOpen(false)
      setMessage(
        trimmed
          ? 'Note saved for your coach.'
          : 'Note cleared. Your thumb is still saved.',
      )
    } catch {
      setMessage('The note did not save. Try again?')
    } finally {
      setBusy(false)
    }
  }

  function appendTranscript(text: string) {
    setNoteDraft((current) =>
      `${current}${current ? ' ' : ''}${text}`.slice(0, 140),
    )
    setMicError(null)
  }

  return (
    <div
      className={['thumb-feedback', className].filter(Boolean).join(' ')}
      aria-describedby={helpId}
    >
      <span className="thumb-feedback__prompt">Did this help?</span>
      <button
        type="button"
        className="thumb-feedback__button"
        aria-pressed={vote === 'up'}
        aria-label="Helped me"
        disabled={busy}
        onClick={() => void choose('up')}
      >
        <span aria-hidden="true">👍</span> Helped me
      </button>
      <button
        type="button"
        className="thumb-feedback__button"
        aria-pressed={vote === 'down'}
        aria-label="Not quite"
        disabled={busy}
        onClick={() => void choose('down')}
      >
        <span aria-hidden="true">👎</span> Not quite
      </button>

      {vote && !noteOpen ? (
        <button
          type="button"
          className="thumb-feedback__notelink"
          onClick={() => {
            setNoteDraft(savedNote ?? '')
            setNoteOpen(true)
            setMessage(null)
          }}
        >
          {savedNote ? 'Edit note' : 'Add a note'}
        </button>
      ) : null}

      {vote && noteOpen ? (
        <div className="thumb-feedback__note">
          <label className="thumb-feedback__notefield">
            <span className="sr-only">Note for your coach</span>
            <textarea
              value={noteDraft}
              onChange={(event) => setNoteDraft(event.target.value.slice(0, 140))}
              maxLength={140}
              rows={2}
              placeholder="Tell your coach what was wrong or what helped"
            />
          </label>
          <div className="thumb-feedback__noteactions">
            <PushToTalkButton
              onTranscript={appendTranscript}
              onError={setMicError}
              disabled={busy}
              label="Hold to speak your note"
            />
            <span className="thumb-feedback__count" aria-live="polite">
              {140 - noteDraft.length}
            </span>
            <button
              type="button"
              className="button button--primary"
              disabled={busy}
              onClick={() => void saveNote()}
            >
              {busy ? 'Saving…' : 'Save note'}
            </button>
            <button
              type="button"
              className="button button--quiet"
              disabled={busy}
              onClick={() => {
                setNoteOpen(false)
                setMicError(null)
              }}
            >
              Cancel
            </button>
          </div>
          {micError ? (
            <span className="assistant-mic-note" role="alert">
              {micError}
            </span>
          ) : null}
        </div>
      ) : null}

      <span className="sr-only" id={helpId}>
        Your coach can see which answer you chose and the note you write, not
        your name. Do not type names, school, or addresses.
      </span>
      <span className="thumb-feedback__message" role="status" aria-live="polite">
        {message}
      </span>
    </div>
  )
}
