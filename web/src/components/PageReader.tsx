import { useEffect, useState } from 'react'

type PageReaderProps = {
  src: string
  fallbackSrc?: string | null
  alt: string
}

export default function PageReader({
  src,
  fallbackSrc = null,
  alt,
}: PageReaderProps) {
  const [zoom, setZoom] = useState(1)
  const [expanded, setExpanded] = useState(false)
  const [current, setCurrent] = useState(src)

  useEffect(() => {
    setCurrent(src)
    setZoom(1)
  }, [src])

  useEffect(() => {
    if (!expanded) {
      return
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setExpanded(false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [expanded])

  return (
    <div className={`page-reader ${expanded ? 'page-reader--expanded' : ''}`}>
      <div className="reader-toolbar" aria-label="Page reader controls">
        <button
          type="button"
          className="button button--quiet"
          onClick={() => setZoom((value) => Math.max(1, value - 0.25))}
          disabled={zoom <= 1}
        >
          Zoom out
        </button>
        <button
          type="button"
          className="button button--quiet"
          onClick={() => setZoom((value) => Math.min(3, value + 0.25))}
          disabled={zoom >= 3}
        >
          Zoom in
        </button>
        <button
          type="button"
          className="button button--quiet"
          onClick={() => setZoom(1)}
        >
          Fit width
        </button>
        <span className="reader-zoom">{Math.round(zoom * 100)}%</span>
        <button
          type="button"
          className="button button--quiet"
          onClick={() => setExpanded((value) => !value)}
        >
          {expanded ? 'Close reader' : 'Full screen'}
        </button>
      </div>
      <div className="reader-stage">
        <img
          src={current}
          alt={alt}
          style={{ width: `${zoom * 100}%` }}
          onError={() => {
            if (fallbackSrc && current !== fallbackSrc) {
              setCurrent(fallbackSrc)
            }
          }}
        />
      </div>
    </div>
  )
}
