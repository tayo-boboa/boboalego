import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from 'react'
import {
  ApiRequestError,
  askCurriculum,
  getSlideAssistance,
  type ChatTurn,
  type CurriculumBrief,
  type Mode,
} from '../api'
import PushToTalkButton from './PushToTalkButton'
import { useSpeech } from '../hooks/useSpeech'
import ThumbFeedback from './ThumbFeedback'

type Audience = 'student' | 'facilitator'

type Message = {
  id: number
  role: 'assistant' | 'user'
  text: string
  intent?: string
  citations?: string[]
  requestId?: string
}

type CurriculumAssistantProps = {
  sessionNumber: number
  slideNumber: number
  ageMode: Mode
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'The slide helper could not answer. Ask your coach or try again.'
}

function providerLabel(provider: string): string {
  if (provider === 'groq') {
    return 'Groq'
  }
  if (provider === 'openrouter') {
    return 'OpenRouter'
  }
  if (provider === 'gemini') {
    return 'Gemini'
  }
  if (provider === 'openai') {
    return 'OpenAI'
  }
  return 'Grounded guide'
}

function citationLabel(value: string): string {
  const slide = value.match(/^slides-(\d+)#s(\d+)$/)
  if (slide) {
    return `Slide ${Number(slide[2])}`
  }
  const activity = value.match(/^activity-(\d+)-(\d+)$/)
  if (activity) {
    return `Activity ${activity[2]}`
  }
  const outcome = value.match(/^outcome-(\d+)-(\d+)$/)
  if (outcome) {
    return `Outcome ${outcome[1]}-${outcome[2]}`
  }
  const notebook = value.match(/^student-engineering-book#p(\d+)$/)
  if (notebook) {
    return `Notebook page ${Number(notebook[1])}`
  }
  if (value.startsWith('bioglow-book-')) {
    return 'Book 1 build'
  }
  if (value.startsWith('book2:')) {
    return 'Book 2 build'
  }
  return value
}

export default function CurriculumAssistant({
  sessionNumber,
  slideNumber,
  ageMode,
}: CurriculumAssistantProps) {
  const [audience, setAudience] = useState<Audience>('student')
  const [brief, setBrief] = useState<CurriculumBrief | null>(null)
  const [suggestions, setSuggestions] = useState<string[]>([])
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [hintLevel, setHintLevel] = useState(0)
  const [provider, setProvider] = useState('guide')
  const [reload, setReload] = useState(0)
  const [micError, setMicError] = useState<string | null>(null)
  const [listening, setListening] = useState(false)
  const endRef = useRef<HTMLDivElement>(null)
  const nextId = useRef(1)

  function addMessage(message: Omit<Message, 'id'>) {
    setMessages((current) => [
      ...current,
      { ...message, id: nextId.current++ },
    ])
  }

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    setBrief(null)
    setSuggestions([])
    setMessages([])
    setHintLevel(0)
    setProvider('guide')
    nextId.current = 1
    getSlideAssistance(sessionNumber, slideNumber, audience, ageMode)
      .then((data) => {
        if (cancelled) {
          return
        }
        setBrief(data.brief)
        setSuggestions(data.suggestions)
        setMessages([
          {
            id: nextId.current++,
            role: 'assistant',
            text: data.starter,
            intent: 'start',
            requestId: data.request_id ?? undefined,
          },
        ])
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(errorMessage(caught))
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })
    return () => {
      cancelled = true
    }
  }, [sessionNumber, slideNumber, audience, ageMode, reload])

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'nearest' })
  }, [messages, busy])

  const speech = useSpeech()

  function readLast() {
    const last = [...messages]
      .reverse()
      .find((message) => message.role === 'assistant')
    if (last) {
      speech.speak(last.text)
    }
  }


  async function send(text: string) {
    const message = text.trim()
    if (!message || busy || loading) {
      return
    }
    setError(null)
    setBusy(true)
    addMessage({ role: 'user', text: message })
    const history: ChatTurn[] = messages.map((item) => ({
      role: item.role,
      text: item.text,
    }))
    history.push({ role: 'user', text: message })
    const trimmedHistory = history.slice(-8)
    try {
      const reply = await askCurriculum({
        session: sessionNumber,
        slide: slideNumber,
        message,
        audience,
        age_mode: ageMode,
        hint_level: hintLevel,
        history: trimmedHistory,
      })
      addMessage({
        role: 'assistant',
        text: reply.reply,
        intent: reply.intent,
        citations: reply.citations,
        requestId: reply.request_id ?? undefined,
      })
      setSuggestions(reply.suggestions)
      setProvider(reply.provider)
      if (reply.intent === 'hint') {
        setHintLevel(reply.hint_level)
      }
    } catch (caught) {
      setError(errorMessage(caught))
      addMessage({
        role: 'assistant',
        text: 'I could not reach the slide helper. Ask your coach or try again.',
      })
    } finally {
      setBusy(false)
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = input
    setInput('')
    void send(value)
  }

  const hintCount = brief?.hint_count ?? 3

  return (
    <section
      className="assistant-panel assistant-panel--live"
      aria-labelledby="assistant-title"
    >
      <div className="assistant-panel__top">
        <div>
          <p className="eyebrow">Assistance</p>
          <h2 id="assistant-title">
            <span className="assistant-emoji" aria-hidden="true">
              🦉
            </span>{' '}
            Slide helper
          </h2>
        </div>
        <span className="count-pill">
          {brief?.role_label ?? 'Loading'}
        </span>
      </div>

      <div
        className="assistant-toggle"
        role="group"
        aria-label="Assistant view"
      >
        <button
          type="button"
          className={audience === 'student' ? 'is-active' : ''}
          aria-pressed={audience === 'student'}
          disabled={busy}
          onClick={() => setAudience('student')}
        >
          Guide me
        </button>
        <button
          type="button"
          className={audience === 'facilitator' ? 'is-active' : ''}
          aria-pressed={audience === 'facilitator'}
          disabled={busy}
          onClick={() => setAudience('facilitator')}
        >
          Facilitator
        </button>
      </div>

      {brief ? (
        <>
          <p className="assistant-goal">{brief.goal}</p>
          {brief.vocabulary.length > 0 ? (
            <dl className="assistant-vocab">
              {brief.vocabulary.slice(0, 3).map((term) => (
                <div key={term.term}>
                  <dt>{term.term}</dt>
                  <dd>{term.definition}</dd>
                </div>
              ))}
            </dl>
          ) : null}
        </>
      ) : null}

      {loading ? (
        <p className="assistant-loading" role="status">
          Loading the slide helper…
        </p>
      ) : null}

      {error && !brief ? (
        <div className="assistant-error" role="alert">
          <p>{error}</p>
          <button
            type="button"
            className="button button--quiet"
            onClick={() => setReload((value) => value + 1)}
          >
            Try again
          </button>
        </div>
      ) : null}

      {brief ? (
        <>
          <div
            className="assistant-thread"
            aria-live="polite"
            aria-label="Conversation"
          >
            {messages.map((message) => (
              <div
                className={`assistant-message assistant-message--${message.role}`}
                key={message.id}
              >
                <span className="assistant-message__who">
                  {message.role === 'assistant'
                    ? audience === 'facilitator'
                      ? '🧑‍🏫 Facilitator'
                      : '🦉 Guide'
                    : 'You'}
                </span>
                <p>{message.text}</p>
                {message.citations && message.citations.length > 0 ? (
                  <p className="assistant-grounding">
                    Grounded in:{' '}
                    {message.citations.map(citationLabel).join(' · ')}
                  </p>
                ) : null}
                {message.role === 'assistant' && message.requestId ? (
                  <ThumbFeedback requestId={message.requestId} />
                ) : null}
              </div>
            ))}
            {busy ? (
              <div className="assistant-message assistant-message--assistant assistant-message--typing">
                <span className="assistant-message__who">🦉 Guide</span>
                <p>Thinking…</p>
              </div>
            ) : null}
            <div ref={endRef} />
          </div>

          {error ? (
            <p className="assistant-error" role="alert">
              {error}
            </p>
          ) : null}

          <div className="assistant-tools">
            <button
              type="button"
              className="assistant-read"
              onClick={readLast}
              disabled={busy}
            >
              🔊 Read reply
            </button>
            {audience === 'student' && hintLevel > 0 ? (
              <span className="assistant-hint-meter">
                Hint {Math.min(hintLevel, hintCount)} of {hintCount}
              </span>
            ) : null}
          </div>
          {speech.hint ? (
            <p className="assistant-mic-note" role="status">
              {speech.hint}
            </p>
          ) : null}

          <div className="assistant-chips" aria-label="Suggested questions">
            {suggestions.map((prompt) => (
              <button
                type="button"
                className="assistant-chip"
                key={prompt}
                disabled={busy || loading}
                onClick={() => void send(prompt)}
              >
                {prompt}
              </button>
            ))}
          </div>

          <form
            className="assistant-input assistant-input--voice"
            onSubmit={onSubmit}
          >
            <input
              className="input"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder={
                listening
                  ? 'Listening… release the mic when you finish'
                  : audience === 'facilitator'
                    ? 'Ask for a move or a listen-for'
                    : 'Ask or hold the mic'
              }
              aria-label="Ask about this slide"
              disabled={busy || loading}
              maxLength={600}
            />
            <PushToTalkButton
              onTranscript={setInput}
              onError={setMicError}
              onListeningChange={setListening}
              disabled={busy || loading}
              label="Hold to ask about this slide"
            />
            <button
              className="button button--primary"
              type="submit"
              disabled={busy || loading || listening || !input.trim()}
            >
              Send
            </button>
          </form>

          {micError ? (
            <p className="assistant-mic-note" role="alert">
              {micError}
            </p>
          ) : null}

          <p className="assistant-note">
            {audience === 'facilitator'
              ? `Engine: ${providerLabel(provider)} · facilitator view follows the current slide and its notes.`
              : 'Ask about this slide. If it’s coming later, I’ll tell you.'}
          </p>
        </>
      ) : null}
    </section>
  )
}
