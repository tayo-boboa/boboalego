import { useEffect, useRef, useState } from 'react'
import {
  ApiRequestError,
  askQuestion,
  type AskReply,
  type Mode,
} from '../api'

type AskProps = {
  ageMode: Mode
  onBack: () => void
}

type SpeechAlternative = { transcript: string }
type SpeechResult = {
  isFinal: boolean
  length: number
  [index: number]: SpeechAlternative
}
type SpeechEvent = {
  resultIndex: number
  results: {
    length: number
    [index: number]: SpeechResult
  }
}
type SpeechErrorEvent = { error: string }
type SpeechRecognitionLike = {
  continuous: boolean
  interimResults: boolean
  lang: string
  start: () => void
  stop: () => void
  abort: () => void
  onresult: ((event: SpeechEvent) => void) | null
  onerror: ((event: SpeechErrorEvent) => void) | null
  onend: (() => void) | null
}
type SpeechRecognitionCtor = new () => SpeechRecognitionLike

declare global {
  interface Window {
    SpeechRecognition?: SpeechRecognitionCtor
    webkitSpeechRecognition?: SpeechRecognitionCtor
  }
}

const MAX_LISTEN_MS = 15_000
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
  const [listening, setListening] = useState(false)
  const [voiceUsed, setVoiceUsed] = useState(false)
  const [voiceSupported, setVoiceSupported] = useState(true)
  const [voiceError, setVoiceError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [expanded, setExpanded] = useState(false)
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  const maxTimerRef = useRef<number | undefined>(undefined)

  useEffect(() => {
    setVoiceSupported(
      Boolean(window.SpeechRecognition || window.webkitSpeechRecognition),
    )
    return () => {
      recognitionRef.current?.abort()
      if (maxTimerRef.current) {
        window.clearTimeout(maxTimerRef.current)
      }
      window.speechSynthesis?.cancel()
    }
  }, [])

  function clearMaxTimer() {
    if (maxTimerRef.current) {
      window.clearTimeout(maxTimerRef.current)
      maxTimerRef.current = undefined
    }
  }

  function stopListening() {
    clearMaxTimer()
    recognitionRef.current?.stop()
    setListening(false)
  }

  function cancelListening() {
    clearMaxTimer()
    recognitionRef.current?.abort()
    recognitionRef.current = null
    setListening(false)
    setTranscript('')
    setVoiceUsed(false)
    setVoiceError(null)
  }

  function startListening() {
    if (listening || busy) {
      return
    }
    const Ctor = window.SpeechRecognition ?? window.webkitSpeechRecognition
    if (!Ctor) {
      setVoiceSupported(false)
      setVoiceError('Voice is not available in this browser. Type your question instead.')
      return
    }
    setVoiceError(null)
    setError(null)
    const recognition = new Ctor()
    recognition.continuous = false
    recognition.interimResults = true
    recognition.lang = 'en-GB'
    recognition.onresult = (event) => {
      let text = ''
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        text += event.results[index][0]?.transcript ?? ''
      }
      setTranscript(text.trim())
    }
    recognition.onerror = (event) => {
      setListening(false)
      clearMaxTimer()
      setVoiceError(
        event.error === 'not-allowed'
          ? 'I need microphone permission. Ask a coach or type your question.'
          : 'I could not hear that. Try again or type your question.',
      )
    }
    recognition.onend = () => {
      setListening(false)
      clearMaxTimer()
    }
    try {
      recognition.start()
    } catch {
      setVoiceError('I could not start the microphone. Type your question instead.')
      return
    }
    recognitionRef.current = recognition
    setListening(true)
    setVoiceUsed(true)
    maxTimerRef.current = window.setTimeout(() => {
      recognition.stop()
      setListening(false)
    }, MAX_LISTEN_MS)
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

  function readAloud() {
    if (!answer || !window.speechSynthesis) {
      return
    }
    const text = expanded ? answer.full_reply : answer.reply
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
  }

  function askAnother() {
    setAnswer(null)
    setTranscript('')
    setVoiceUsed(false)
    setVoiceError(null)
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
            Hold the mic and speak, or type a question. Answers come from the
            club sources. Audio is not saved.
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
                  startListening()
                }}
                onPointerUp={stopListening}
                onPointerLeave={() => {
                  if (listening) {
                    stopListening()
                  }
                }}
                onPointerCancel={stopListening}
                onContextMenu={(event) => event.preventDefault()}
                disabled={busy}
                aria-label="Hold to talk"
              >
                <span className="ask-mic__icon" aria-hidden="true">
                  🎙️
                </span>
                <span>{listening ? 'Listening… release to stop' : 'Hold to talk'}</span>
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
            placeholder="Type a question, or hold the mic to speak…"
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
                  onClick={readAloud}
                >
                  Read aloud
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
