import { useEffect, useState } from 'react'

type Cameo = {
  src: string
  name: string
  line: string
}

const CAMEOS: Cameo[] = [
  {
    src: '/fun/sprout-bounce.gif',
    name: 'Sprout',
    line: 'Leaf me a little room. I am growing a great idea!',
  },
  {
    src: '/fun/worm-peek.gif',
    name: 'Wiggle',
    line: 'Just popping up to say hello. Keep building!',
  },
  {
    src: '/fun/robo-boop.gif',
    name: 'Boop',
    line: 'Beep boop. Try the silliest idea first.',
  },
]

const VISIBLE_MS = 9000
const FIRST_DELAY_MS = 6000
const GAP_MIN_MS = 26000
const GAP_MAX_MS = 52000

export default function FunCameo() {
  const [cameo, setCameo] = useState<Cameo | null>(null)

  useEffect(() => {
    if (
      typeof window === 'undefined' ||
      window.matchMedia('(prefers-reduced-motion: reduce)').matches
    ) {
      return
    }

    let cancelled = false
    let hideTimer: number | undefined
    let nextTimer: number | undefined
    let lastIndex = -1

    function show() {
      if (cancelled) {
        return
      }
      let index = Math.floor(Math.random() * CAMEOS.length)
      if (index === lastIndex) {
        index = (index + 1) % CAMEOS.length
      }
      lastIndex = index
      setCameo(CAMEOS[index])
      hideTimer = window.setTimeout(() => {
        if (!cancelled) {
          setCameo(null)
        }
      }, VISIBLE_MS)
      const gap = GAP_MIN_MS + Math.random() * (GAP_MAX_MS - GAP_MIN_MS)
      nextTimer = window.setTimeout(show, VISIBLE_MS + gap)
    }

    const firstTimer = window.setTimeout(
      show,
      FIRST_DELAY_MS + Math.random() * 4000,
    )

    return () => {
      cancelled = true
      window.clearTimeout(firstTimer)
      if (hideTimer) {
        window.clearTimeout(hideTimer)
      }
      if (nextTimer) {
        window.clearTimeout(nextTimer)
      }
    }
  }, [])

  if (!cameo) {
    return null
  }

  return (
    <aside className="fun-cameo" aria-live="polite">
      <button
        className="fun-cameo__close"
        type="button"
        aria-label="Close the visiting critter"
        onClick={() => setCameo(null)}
      >
        ×
      </button>
      <img src={cameo.src} alt="" />
      <div className="fun-cameo__bubble">
        <strong>{cameo.name}</strong>
        <span>{cameo.line}</span>
      </div>
    </aside>
  )
}
