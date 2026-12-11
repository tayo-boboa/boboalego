import { useCallback, useEffect, useRef, useState } from 'react'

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

type UsePushToTalkOptions = {
  onTranscript: (text: string) => void
  maxMs?: number
}

export function usePushToTalk({
  onTranscript,
  maxMs = 15_000,
}: UsePushToTalkOptions) {
  const [listening, setListening] = useState(false)
  const [supported, setSupported] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)
  const maxTimerRef = useRef<number | undefined>(undefined)
  const pressStartRef = useRef<number | null>(null)
  const transcriptRef = useRef(onTranscript)

  useEffect(() => {
    transcriptRef.current = onTranscript
  }, [onTranscript])

  useEffect(() => {
    setSupported(
      Boolean(window.SpeechRecognition || window.webkitSpeechRecognition),
    )
    return () => {
      recognitionRef.current?.abort()
      if (maxTimerRef.current) {
        window.clearTimeout(maxTimerRef.current)
      }
    }
  }, [])

  const clearMaxTimer = useCallback(() => {
    if (maxTimerRef.current) {
      window.clearTimeout(maxTimerRef.current)
      maxTimerRef.current = undefined
    }
  }, [])

  const stopNow = useCallback(() => {
    clearMaxTimer()
    pressStartRef.current = null
    recognitionRef.current?.stop()
    setListening(false)
  }, [clearMaxTimer])

  const stop = useCallback(() => {
    const started = pressStartRef.current
    pressStartRef.current = null
    // A quick tap should turn the mic on, not start and stop instantly.
    // Holding for longer than this behaves like press-to-talk.
    if (started !== null && Date.now() - started < 300) {
      return
    }
    stopNow()
  }, [stopNow])

  const cancel = useCallback(() => {
    clearMaxTimer()
    pressStartRef.current = null
    recognitionRef.current?.abort()
    recognitionRef.current = null
    setListening(false)
    setError(null)
  }, [clearMaxTimer])

  const start = useCallback(() => {
    if (listening) {
      return
    }
    const Ctor = window.SpeechRecognition ?? window.webkitSpeechRecognition
    if (!Ctor) {
      setSupported(false)
      setError(
        'Voice is not available in this browser. Type your question instead.',
      )
      return
    }
    setError(null)
    const recognition = new Ctor()
    recognition.continuous = false
    recognition.interimResults = true
    recognition.lang = 'en-GB'
    recognition.onresult = (event) => {
      let text = ''
      for (
        let index = event.resultIndex;
        index < event.results.length;
        index += 1
      ) {
        text += event.results[index][0]?.transcript ?? ''
      }
      transcriptRef.current(text.trim())
    }
    recognition.onerror = (event) => {
      setListening(false)
      clearMaxTimer()
      const messages: Record<string, string> = {
        'not-allowed':
          'Microphone permission is blocked. Allow the mic in your browser, or type your question.',
        'service-not-allowed':
          'Voice is blocked by the browser. Type your question instead.',
        'audio-capture':
          'I could not find a microphone. Type your question instead.',
        network:
          'Voice needs an internet connection. Type your question instead.',
        'no-speech':
          'I did not hear anything. Tap the mic and try again, or type your question.',
      }
      if (event.error === 'aborted') {
        setError(null)
        return
      }
      setError(
        messages[event.error] ??
          'I could not hear that. Try again or type your question.',
      )
    }
    recognition.onend = () => {
      setListening(false)
      clearMaxTimer()
    }
    try {
      recognition.start()
    } catch {
      setError(
        'I could not start the microphone. Type your question instead.',
      )
      return
    }
    recognitionRef.current = recognition
    pressStartRef.current = Date.now()
    setListening(true)
    maxTimerRef.current = window.setTimeout(() => {
      recognition.stop()
      setListening(false)
    }, maxMs)
  }, [clearMaxTimer, listening, maxMs])

  return { listening, supported, error, start, stop, stopNow, cancel }
}
