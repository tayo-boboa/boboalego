import {
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from 'react'
import {
  ApiRequestError,
  askBuild,
  getBuildAssistance,
  type BuildBrief,
  type ChatTurn,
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

type BuildAssistantProps = {
  buildId: string
  page: number
  ageMode: Mode
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'The build helper lost the connection for a moment. Try again.'
}

type BuildAskPayload = Parameters<typeof askBuild>[0]

async function askBuildWithRetry(payload: BuildAskPayload) {
  try {
    return await askBuild(payload)
  } catch (first) {
    // A provider timeout or a dropped local request is usually transient.
    // Retry once before showing the child a failure message.
    await new Promise((resolve) => window.setTimeout(resolve, 700))
    try {
      return await askBuild(payload)
    } catch {
      throw first
    }
  }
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
  const page = value.match(/^.+?#p(\d+)$/)
  if (page) {
    return `Page ${Number(page[1])}`
  }
  const step = value.match(/step(\d+)(?:\.(\d+))?/)
  if (step) {
    return `Step ${Number(step[1])}${step[2] ? `.${Number(step[2])}` : ''}`
  }
  if (value.startsWith('bioglow-book-1')) {
    return 'Book 1'
  }
  if (value.startsWith('book2:') || value.includes('book2')) {
    return 'Book 2'
  }
  if (value.includes('animal-alarm')) {
    return 'Animal Alarm'
  }
  if (value.includes('treehouse')) {
    return 'Treehouse Camp'
  }
  return value
}

export default function BuildAssistant({
  buildId,
  page,
  ageMode,
}: BuildAssistantProps) {
  const [audience, setAudience] = useState<Audience>('student')
  const [brief, setBrief] = useState<BuildBrief | null>(null)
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
    getBuildAssistance(buildId, page, audience, ageMode)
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
  }, [buildId, page, audience, ageMode, reload])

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
      const reply = await askBuildWithRetry({
        build_id: buildId,
        page,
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
        text: 'I lost the build helper for a moment. Try that question again — your page is still here.',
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
  const pieces = brief?.pieces.slice(0, 6) ?? []

  return (
    <section
      className="assistant-panel assistant-panel--live assistant-panel--build"
      aria-labelledby="build-assistant-title"
    >
      <div className="assistant-panel__top">
        <div>
          <p className="eyebrow">Assistance</p>
          <h2 id="build-assistant-title">
            <span className="assistant-emoji" aria-hidden="true">
              🧱
            </span>{' '}
            Build helper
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
          {brief.safety.length > 0 ? (
            <div className="assistant-safety">
              <strong>Safety first</strong>
              <span>{brief.safety.join(' ')}</span>
            </div>
          ) : null}
          {pieces.length > 0 ? (
            <div className="assistant-pieces">
              <span className="assistant-pieces__title">
                Pieces on this page
              </span>
              <ul>
                {pieces.map((piece) => (
                  <li key={`${piece.label}-${piece.quantity}`}>
                    {piece.quantity ? (
                      <span className="assistant-piece-qty">
                        {piece.quantity}×
                      </span>
                    ) : null}
                    <span>{piece.label}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </>
      ) : null}

      {loading ? (
        <p className="assistant-loading" role="status">
          Loading the build helper…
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
                      : '🧱 Build guide'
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
                <span className="assistant-message__who">
                  🧱 Build guide
                </span>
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
                    ? 'Ask for a move or a check'
                    : 'Ask or hold the mic'
              }
              aria-label="Ask about this build page"
              disabled={busy || loading}
              maxLength={600}
            />
            <PushToTalkButton
              onTranscript={setInput}
              onError={setMicError}
              onListeningChange={setListening}
              disabled={busy || loading}
              label="Hold to ask about this build page"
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
              ? `Engine: ${providerLabel(provider)} · facilitator view follows this page’s build description, pieces, and assembly check.`
              : 'Ask about this build page. If it’s on a later page, I’ll tell you.'}
          </p>
        </>
      ) : null}
    </section>
  )
}
