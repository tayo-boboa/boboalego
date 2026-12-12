import { useState } from 'react'
import {
  ApiRequestError,
  askQuestion,
  type AskReply,
  type Mode,
} from '../api'
import ThumbFeedback from '../components/ThumbFeedback'
import { usePushToTalk } from '../hooks/usePushToTalk'
import { useSpeech } from '../hooks/useSpeech'

type AskProps = {
  ageMode: Mode
  onBack: () => void
}

const DEFAULT_SUGGESTIONS = [
  'What is biodiversity?',
  'What is a sensor?',
  'What is a habitat?',
  'What is a wildlife biologist?',
]

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'I could not reach the club sources. Ask your coach or try again.'
}

export default function Ask({ ageMode, onBack }: AskProps) {
  const [transcript, setTranscript] = useState('')
  const [answer, setAnswer] = useState<AskReply | null>(null)
  const [suggestions, setSuggestions] = useState(DEFAULT_SUGGESTIONS)
  const [voiceUsed, setVoiceUsed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [expanded, setExpanded] = useState(false)

  const {
    listening,
    supported: voiceSupported,
    error: voiceError,
    start,
    stop,
    stopNow,
    cancel,
  } = usePushToTalk({
    onTranscript: (text) => {
      setTranscript(text)
      setVoiceUsed(true)
    },
  })

  function cancelListening() {
    cancel()
    setTranscript('')
    setVoiceUsed(false)
  }

  async function send(text = transcript) {
    const message = text.trim()
    if (!message || busy) {
      return
    }
    setBusy(true)
    setError(null)
    setExpanded(false)
    try {
      const reply = await askQuestion({
        message,
        age_mode: ageMode,
      })
      setAnswer(reply)
      setSuggestions(
        reply.suggestions.length > 0 ? reply.suggestions : DEFAULT_SUGGESTIONS,
      )
      setTranscript('')
      setVoiceUsed(false)
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setBusy(false)
    }
  }

  const speech = useSpeech()

  function readAloud() {
    if (!answer) {
      return
    }
    speech.speak(expanded ? answer.full_reply : answer.reply)
  }

  function askAnother() {
    setAnswer(null)
    setTranscript('')
    setVoiceUsed(false)
    setError(null)
    setExpanded(false)
  }

  const answerText = answer
    ? expanded
      ? answer.full_reply
      : answer.reply
    : ''
  const canExpand = Boolean(
    answer && answer.full_reply && answer.full_reply !== answer.reply,
  )

  return (
    <main className="site-width home-main ask-screen">
      <section className="screen-heading">
        <div>
          <button className="back-link" type="button" onClick={onBack}>
            ← Home
          </button>
          <p className="eyebrow">Ask</p>
          <h1>Ask BoboaConsul.</h1>
          <p className="lede">
            Hold or tap the mic and speak, or type a question. Answers come
            from the club sources. Audio is not saved.
          </p>
        </div>
      </section>

      <div className="ask-layout">
        <section className="ask-main" aria-labelledby="ask-mic-title">
          <div className="ask-voice">
            <div>
              <p className="eyebrow">Push to talk</p>
              <h2 id="ask-mic-title">What do you want to know?</h2>
            </div>
            <div className="ask-voice__controls">
              <button
                type="button"
                className={`ask-mic ${listening ? 'is-listening' : ''}`}
                onPointerDown={(event) => {
                  event.preventDefault()
                  if (listening) {
                    stopNow()
                  } else {
                    start()
                  }
                }}
                onPointerUp={() => {
                  if (listening) {
                    stop()
                  }
                }}
                onPointerCancel={stopNow}
                onContextMenu={(event) => event.preventDefault()}
                disabled={busy}
                aria-label={
                  listening
                    ? 'Listening. Tap or release to stop.'
                    : 'Hold or tap to talk'
                }
              >
                <span className="ask-mic__icon" aria-hidden="true">
                  🎙️
                </span>
                <span>
                  {listening
                    ? 'Listening… tap or release to stop'
                    : 'Hold or tap to talk'}
                </span>
              </button>
              {listening ? (
                <button
                  className="button button--quiet"
                  type="button"
                  onClick={cancelListening}
                >
                  Cancel
                </button>
              ) : null}
            </div>
            {!voiceSupported ? (
              <p className="ask-hint">
                Voice is not available in this browser. Type your question
                below.
              </p>
            ) : null}
            {voiceError ? (
              <p className="ask-hint ask-hint--warn" role="status">
                {voiceError}
              </p>
            ) : null}
            {voiceUsed && transcript && !listening ? (
              <p className="ask-hint">
                Check the words, then send. Nothing is sent until you tap Send.
              </p>
            ) : null}
          </div>

          <label className="field ask-transcript-label" htmlFor="ask-transcript">
            <span>Your question</span>
          </label>
          <textarea
            id="ask-transcript"
            className="ask-transcript"
            value={transcript}
            onChange={(event) => setTranscript(event.target.value)}
            placeholder="Type a question, or use the mic to speak…"
            rows={3}
            maxLength={600}
          />
          <div className="ask-actions">
            <button
              className="button button--primary"
              type="button"
              onClick={() => void send()}
              disabled={!transcript.trim() || busy || listening}
            >
              {busy ? 'Looking…' : 'Send question'}
            </button>
            <button
              className="button button--quiet"
              type="button"
              onClick={() => setTranscript('')}
              disabled={!transcript || busy}
            >
              Clear
            </button>
          </div>

          {error ? (
            <p className="error-banner" role="alert">
              {error}
            </p>
          ) : null}

          {answer ? (
            <section
              className={`ask-answer ask-answer--${answer.status}`}
              aria-live="polite"
              aria-labelledby="ask-answer-title"
            >
              <div className="ask-answer__top">
                <div>
                  <p className="eyebrow">Answer</p>
                  <h2 id="ask-answer-title">
                    {answer.status === 'candidates'
                      ? 'Which one did you mean?'
                      : answer.status === 'refused'
                        ? 'I need a little help'
                        : 'Here is what I found.'}
                  </h2>
                </div>
                <span className="count-pill">
                  {answer.status === 'answered'
                    ? 'Grounded'
                    : answer.status === 'candidates'
                      ? 'Choose one'
                      : 'Ask a coach'}
                </span>
              </div>
              <p className="ask-answer__text">{answerText}</p>
              <div className="ask-answer__actions">
                <button
                  className="button button--quiet"
                  type="button"
                  onClick={() =>
                    speech.speaking ? speech.stop() : readAloud()
                  }
                >
                  {speech.speaking ? 'Stop reading' : 'Read aloud'}
                </button>
                {canExpand ? (
                  <button
                    className="button button--quiet"
                    type="button"
                    onClick={() => setExpanded((value) => !value)}
                  >
                    {expanded ? 'Show less' : 'Tell me more'}
                  </button>
                ) : null}
                <button
                  className="button button--quiet"
                  type="button"
                  onClick={askAnother}
                >
                  Ask another
                </button>
              </div>
              {speech.hint ? (
                <p className="assistant-mic-note" role="status">
                  {speech.hint}
                </p>
              ) : null}
              <ThumbFeedback requestId={answer.request_id} />
            </section>
          ) : null}
        </section>

        <aside className="ask-side" aria-labelledby="ask-suggestions-title">
          <p className="eyebrow">Try one</p>
          <h2 id="ask-suggestions-title">Tap a question.</h2>
          <div className="ask-suggestions">
            {suggestions.map((suggestion) => (
              <button
                className="ask-suggestion"
                key={suggestion}
                type="button"
                onClick={() => void send(suggestion)}
                disabled={busy}
              >
                {suggestion}
              </button>
            ))}
          </div>
          <div className="ask-note">
            <strong>Safe by design</strong>
            <p>
              No links, no personal data, and no saved audio. If I do not know,
              I will ask you to check with a coach.
            </p>
          </div>
        </aside>
      </div>
    </main>
  )
}
