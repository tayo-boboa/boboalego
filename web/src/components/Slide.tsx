import type { BuildRef, Slide as SlideData } from '../api'
import { slideEmoji } from '../slideEmoji'

type SlideProps = {
  slide: SlideData
  projector?: boolean
  onRead?: () => void
  build?: BuildRef | null
  onOpenBuild?: () => void
}

export default function Slide({
  slide,
  projector = false,
  onRead,
  build = null,
  onOpenBuild,
}: SlideProps) {
  return (
    <article
      className={`slide-card ${projector ? 'slide-card--projector' : ''}`}
      aria-labelledby={`slide-title-${slide.number}`}
    >
      <div className="slide-meta">
        <span className="slide-kind">
          {slideEmoji(slide.kind)} {slide.kind.replaceAll('_', ' ')}
        </span>
        <span>Slide {slide.number}</span>
      </div>
      <h2 id={`slide-title-${slide.number}`}>{slide.title}</h2>

      {!projector &&
      (slide.notebook_pages.length > 0 || slide.notepad) ? (
        <p className="slide-notebook-hint">
          ✏️{' '}
          {slide.notebook_pages.length > 0
            ? `Engineering Notebook page ${slide.notebook_pages.join(', ')}`
            : 'Notepad'}{' '}
          below
        </p>
      ) : null}

      {slide.bullets.length > 0 ? (
        <ul className="slide-bullets">
          {slide.bullets.map((bullet) => (
            <li key={bullet}>{bullet}</li>
          ))}
        </ul>
      ) : null}

      {slide.image_url ? (
        <img
          className="slide-render"
          src={slide.image_url}
          alt={`Original slide ${slide.number}: ${slide.title}`}
          loading="lazy"
        />
      ) : slide.images.length > 0 ? (
        <div className="slide-images">
          {slide.images.map((image) => (
            <img
              key={image.url}
              src={image.url}
              alt={image.alt}
              loading="lazy"
            />
          ))}
        </div>
      ) : null}

      {build && onOpenBuild && !projector ? (
        <div className="slide-build">
          <div>
            <span className="card-kicker">
              {build.role === 'reused' ? 'Reused build' : 'Build for this slide'}
            </span>
            <strong>{build.title}</strong>
          </div>
          <button className="button button--primary" type="button" onClick={onOpenBuild}>
            Open build board →
          </button>
        </div>
      ) : null}

      {slide.notes && !projector ? (
        <details className="coach-note">
          <summary>Coach note</summary>
          <p>{slide.notes}</p>
        </details>
      ) : null}

      {!projector && onRead ? (
        <button className="button button--ghost slide-read" type="button" onClick={onRead}>
          Read to me
        </button>
      ) : null}
    </article>
  )
}
