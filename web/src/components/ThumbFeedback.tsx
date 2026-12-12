import { useId, useState } from 'react'
import {
  clearFeedback,
  saveFeedback,
  type FeedbackValue,
} from '../api'

type ThumbFeedbackProps = {
  requestId?: string | null
  className?: string
}

/** One thumbs control for every assistance surface (ADR-0022). */
export default function ThumbFeedback({
  requestId,
  className,
}: ThumbFeedbackProps) {
  const [vote, setVote] = useState<FeedbackValue | null>(null)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const helpId = useId()

  if (!requestId) {
    return null
  }

  async function choose(next: FeedbackValue) {
    if (!requestId || busy) {
      return
    }
    const previous = vote
    const target = previous === next ? null : next
    setVote(target)
    setBusy(true)
    setMessage(null)
    try {
      if (target === null) {
        await clearFeedback(requestId)
        setMessage('Feedback cleared.')
      } else {
        await saveFeedback(requestId, target)
        setMessage('Thanks — this helps your coach.')
      }
    } catch {
      setVote(previous)
      setMessage('That did not save. Try again?')
    } finally {
      setBusy(false)
    }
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
      <span className="sr-only" id={helpId}>
        Your coach can see which answer you chose, not your name.
      </span>
      <span className="thumb-feedback__message" role="status" aria-live="polite">
        {message}
      </span>
    </div>
  )
}
