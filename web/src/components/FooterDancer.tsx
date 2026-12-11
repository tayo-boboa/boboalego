import { useCallback, useEffect, useRef, useState } from 'react'

const FIRST_DANCE_MS = 12_000
const DANCE_MS = 12_000
const DANCE_INTERVAL_MS = 5 * 60 * 1000

export default function FooterDancer() {
  const [dancing, setDancing] = useState(false)
  const hideTimer = useRef<number | undefined>(undefined)

  const triggerDance = useCallback(() => {
    if (hideTimer.current) {
      window.clearTimeout(hideTimer.current)
    }
    setDancing(true)
    hideTimer.current = window.setTimeout(
      () => setDancing(false),
      DANCE_MS,
    )
  }, [])

  useEffect(() => {
    if (
      typeof window === 'undefined' ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      return
    }

    const first = window.setTimeout(triggerDance, FIRST_DANCE_MS)
    const repeat = window.setInterval(triggerDance, DANCE_INTERVAL_MS)

    return () => {
      window.clearTimeout(first)
      window.clearInterval(repeat)
      if (hideTimer.current) {
        window.clearTimeout(hideTimer.current)
      }
    }
  }, [triggerDance])

  return (
    <button
      type="button"
      className={`footer-dancer ${dancing ? 'is-dancing' : ''}`}
      onClick={triggerDance}
      aria-label="Make the club mascot dance"
    >
      <span className="footer-dancer__notes" aria-hidden="true">
        <span>♪</span>
        <span>♫</span>
        <span>♪</span>
      </span>
      <span className="footer-dancer__fig" aria-hidden="true">
        <span className="footer-dancer__hat" />
        <span className="footer-dancer__head" />
        <span className="footer-dancer__eye footer-dancer__eye--left" />
        <span className="footer-dancer__eye footer-dancer__eye--right" />
        <span className="footer-dancer__body" />
        <span className="footer-dancer__arm footer-dancer__arm--left" />
        <span className="footer-dancer__arm footer-dancer__arm--right">
          <span className="footer-dancer__glove" />
        </span>
        <span className="footer-dancer__leg footer-dancer__leg--left" />
        <span className="footer-dancer__leg footer-dancer__leg--right" />
      </span>
      <span className="footer-dancer__bubble" aria-live="polite">
        {dancing ? 'Moonwalk break!' : 'Tap me to dance'}
      </span>
    </button>
  )
}
