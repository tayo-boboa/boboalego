import { useEffect } from 'react'
import { usePushToTalk } from '../hooks/usePushToTalk'

type PushToTalkButtonProps = {
  onTranscript: (text: string) => void
  disabled?: boolean
  onError?: (message: string | null) => void
  onListeningChange?: (listening: boolean) => void
  label?: string
}

export default function PushToTalkButton({
  onTranscript,
  disabled = false,
  onError,
  onListeningChange,
  label = 'Hold to talk',
}: PushToTalkButtonProps) {
  const { listening, supported, error, start, stop, cancel } = usePushToTalk({
    onTranscript,
  })

  useEffect(() => {
    onListeningChange?.(listening)
  }, [listening, onListeningChange])

  useEffect(() => {
    onError?.(error)
  }, [error, onError])

  return (
    <span className="assistant-mic-wrap">
      <button
        type="button"
        className={`assistant-mic ${listening ? 'is-listening' : ''}`}
        onPointerDown={(event) => {
          event.preventDefault()
          start()
        }}
        onPointerUp={stop}
        onPointerLeave={() => {
          if (listening) {
            stop()
          }
        }}
        onPointerCancel={stop}
        onContextMenu={(event) => event.preventDefault()}
        disabled={disabled || !supported}
        aria-label={
          listening ? 'Listening. Release to stop.' : label
        }
        title={
          supported
            ? listening
              ? 'Listening… release to stop'
              : label
            : 'Voice is not available in this browser'
        }
      >
        <span aria-hidden="true">🎙️</span>
      </button>
      {listening ? (
        <button
          type="button"
          className="assistant-mic-cancel"
          onClick={cancel}
          aria-label="Cancel voice input"
        >
          Cancel
        </button>
      ) : null}
    </span>
  )
}
