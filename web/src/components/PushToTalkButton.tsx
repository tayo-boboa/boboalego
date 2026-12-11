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
  const { listening, supported, error, start, stop, stopNow, cancel } =
    usePushToTalk({ onTranscript })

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
        disabled={disabled}
        aria-label={
          listening ? 'Listening. Tap or release to stop.' : label
        }
        title={
          supported
            ? listening
              ? 'Listening… tap the mic to stop'
              : label
            : 'Voice is not available in this browser. Click to see the message.'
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
