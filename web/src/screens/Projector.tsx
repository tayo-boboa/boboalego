import { useEffect } from 'react'
import type { Slide as SlideData } from '../api'
import Slide from '../components/Slide'

type ProjectorProps = {
  slide: SlideData
  onExit: () => void
}

export default function Projector({ slide, onExit }: ProjectorProps) {
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        onExit()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onExit])

  return (
    <div
      className="projector"
      role="dialog"
      aria-modal="true"
      aria-label={`Projector: ${slide.title}`}
    >
      <Slide slide={slide} projector />
      <button className="projector-exit" type="button" onClick={onExit}>
        Exit projector
      </button>
    </div>
  )
}
