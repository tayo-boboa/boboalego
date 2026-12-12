import { useCallback, useEffect, useRef, useState } from 'react'

function pickVoice(
  voices: SpeechSynthesisVoice[],
): SpeechSynthesisVoice | null {
  for (const language of ['en-GB', 'en-US', 'en']) {
    const local = voices.find(
      (voice) =>
        voice.lang?.toLowerCase().startsWith(language.toLowerCase()) &&
        voice.localService,
    )
    if (local) return local
    const any = voices.find((voice) =>
      voice.lang?.toLowerCase().startsWith(language.toLowerCase()),
    )
    if (any) return any
  }
  return voices[0] ?? null
}

/**
 * Shared read-aloud.
 *
 * iOS Safari is stricter than desktop: the voice list arrives asynchronously,
 * a speak() immediately after cancel() can be dropped, and speech requires a
 * real user gesture. The caller must invoke speak() directly from a click.
 */
export function useSpeech() {
  const supported =
    typeof window !== 'undefined' && 'speechSynthesis' in window
  const [speaking, setSpeaking] = useState(false)
  const [hint, setHint] = useState<string | null>(null)
  const voice = useRef<SpeechSynthesisVoice | null>(null)
  const hintTimer = useRef<number | null>(null)

  useEffect(() => {
    if (!supported) return
    const load = () => {
      voice.current = pickVoice(window.speechSynthesis.getVoices())
    }
    load()
    window.speechSynthesis.addEventListener('voiceschanged', load)
    return () => {
      window.speechSynthesis.removeEventListener('voiceschanged', load)
      window.speechSynthesis.cancel()
      if (hintTimer.current) window.clearTimeout(hintTimer.current)
    }
  }, [supported])

  const stop = useCallback(() => {
    if (!supported) return
    window.speechSynthesis.cancel()
    setSpeaking(false)
    setHint(null)
  }, [supported])

  const speak = useCallback(
    (text: string) => {
      if (!supported) {
        setHint('This browser cannot read aloud.')
        return
      }
      const value = text.trim()
      if (!value) return
      const synth = window.speechSynthesis
      setHint(null)

      // Only cancel when something is queued; cancel-then-speak in one tick
      // is dropped by iOS Safari.
      if (synth.speaking || synth.pending) {
        synth.cancel()
      }
      if (synth.paused) {
        synth.resume()
      }

      const utterance = new SpeechSynthesisUtterance(value)
      if (voice.current) {
        utterance.voice = voice.current
      }
      utterance.lang = voice.current?.lang || 'en-GB'
      utterance.rate = 0.95
      utterance.pitch = 1
      utterance.volume = 1
      let started = false
      utterance.onstart = () => {
        started = true
        setSpeaking(true)
        setHint(null)
      }
      utterance.onend = () => setSpeaking(false)
      utterance.onerror = () => {
        setSpeaking(false)
        setHint('Speech failed. Check the device volume.')
      }
      synth.speak(utterance)

      if (hintTimer.current) {
        window.clearTimeout(hintTimer.current)
      }
      hintTimer.current = window.setTimeout(() => {
        if (!started) {
          setSpeaking(false)
          setHint(
            'No audio? On iPhone, turn off the silent switch and raise the volume.',
          )
        }
      }, 1500)
    },
    [supported],
  )

  return { supported, speaking, hint, speak, stop }
}
