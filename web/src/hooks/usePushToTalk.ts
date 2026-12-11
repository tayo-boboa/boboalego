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

  const stop = useCallback(() => {
    clearMaxTimer()
    recognitionRef.current?.stop()
    setListening(false)
  }, [clearMaxTimer])

  const cancel = useCallback(() => {
    clearMaxTimer()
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
      setError(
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
      setError(
        'I could not start the microphone. Type your question instead.',
      )
      return
    }
    recognitionRef.current = recognition
    setListening(true)
    maxTimerRef.current = window.setTimeout(() => {
      recognition.stop()
      setListening(false)
    }, maxMs)
  }, [clearMaxTimer, listening, maxMs])

  return { listening, supported, error, start, stop, cancel }
}
