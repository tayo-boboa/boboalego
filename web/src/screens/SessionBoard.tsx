import { useEffect, useState } from 'react'
import {
  ApiRequestError,
  getSessionDetail,
  type SessionDetail,
} from '../api'
import AssistantPanel from '../components/AssistantPanel'
import Notebook from '../components/Notebook'
import Slide from '../components/Slide'
import Projector from './Projector'
import { slideEmoji } from '../slideEmoji'

type SessionBoardProps = {
  sessionNumber: number
  onBack: () => void
  onOpenBuild: (buildId: string, mode: 'curriculum' | 'game') => void
}

type ViewMode = 'deck' | 'board'

function formatTime(total: number): string {
  const minutes = Math.floor(total / 60)
  const seconds = total % 60
  return `${minutes}:${String(seconds).padStart(2, '0')}`
}

export default function SessionBoard({
  sessionNumber,
  onBack,
  onOpenBuild,
}: SessionBoardProps) {
  const [detail, setDetail] = useState<SessionDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [index, setIndex] = useState(0)
  const [view, setView] = useState<ViewMode>('deck')
  const [projector, setProjector] = useState(false)
  const [notebookPage, setNotebookPage] = useState<number | null>(null)
  const [seconds, setSeconds] = useState(0)
  const [timerRunning, setTimerRunning] = useState(false)

  useEffect(() => {
    let cancelled = false
    setDetail(null)
    setIndex(0)
    setError(null)
    getSessionDetail(sessionNumber)
      .then((session) => {
        if (!cancelled) {
          setDetail(session)
        }
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(
            caught instanceof ApiRequestError
              ? caught.message
              : 'That session board could not load.',
          )
        }
      })
    return () => {
      cancelled = true
    }
  }, [sessionNumber])

  useEffect(() => {
    if (!detail) {
      return
    }
    setNotebookPage(detail.slides[index]?.notebook_pages[0] ?? null)
  }, [detail, index])

  useEffect(() => {
    if (!timerRunning) {
      return
    }
    const timer = window.setInterval(() => {
      setSeconds((value) => value + 1)
    }, 1000)
    return () => window.clearInterval(timer)
  }, [timerRunning])

  useEffect(() => {
    return () => {
      window.speechSynthesis?.cancel()
    }
  }, [])

  const current = detail?.slides[index] ?? null
  const buildForSlide = detail?.builds[0] ?? null
  const slideBuild =
    current?.build_relevant && buildForSlide ? buildForSlide : null
  const prompts = [
    'What do I do first?',
    'What parts do I need?',
    'What should I write in my notebook?',
  ]

  function readCurrent() {
    if (!current || !window.speechSynthesis) {
      return
    }
    const text = [current.title, ...current.bullets].join('. ')
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(text))
  }

  function go(next: number) {
    if (!detail) {
      return
    }
    setIndex(Math.max(0, Math.min(detail.slides.length - 1, next)))
  }

  return (
    <main className="screen-width home-main">
      <section className="screen-heading session-heading">
        <div>
          <button className="back-link" type="button" onClick={onBack}>
            ← Sessions
          </button>
          <p className="eyebrow">
            Session {String(sessionNumber).padStart(2, '0')}
          </p>
          <h1>{detail?.title ?? 'Session board'}</h1>
          <p className="lede">
            {detail
              ? `${detail.slides.length} slides · ${detail.activities.length} activities · ${detail.builds.length} build${detail.builds.length === 1 ? '' : 's'}`
              : 'Loading the reviewed session deck…'}
          </p>
        </div>
        <div className="screen-actions">
          <div className="segmented" role="group" aria-label="Board view">
            <button
              type="button"
              className={view === 'deck' ? 'is-active' : ''}
              aria-pressed={view === 'deck'}
              onClick={() => setView('deck')}
            >
              Deck
            </button>
            <button
              type="button"
              className={view === 'board' ? 'is-active' : ''}
              aria-pressed={view === 'board'}
              onClick={() => setView('board')}
            >
              Board
            </button>
          </div>
          <button
            className="button button--ghost"
            type="button"
            disabled={!current}
            onClick={() => setProjector(true)}
          >
            Projector
          </button>
        </div>
      </section>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {detail && current ? (
        <>
          {view === 'deck' ? (
            <div className="session-workspace">
              <section className="deck-column" aria-label="Session deck">
                <div className="deck-toolbar">
                  <span className="count-pill">
                    {index + 1} / {detail.slides.length}
                  </span>
                  <div className="timer" aria-label="Session timer">
                    <span className="timer-value">{formatTime(seconds)}</span>
                    <button
                      type="button"
                      className="button button--quiet"
                      onClick={() => setTimerRunning((value) => !value)}
                    >
                      {timerRunning ? 'Pause' : 'Start'}
                    </button>
                    <button
                      type="button"
                      className="button button--quiet"
                      onClick={() => {
                        setTimerRunning(false)
                        setSeconds(0)
                      }}
                    >
                      Reset
                    </button>
                  </div>
                </div>

                <Slide
                  slide={current}
                  onRead={readCurrent}
                  build={slideBuild}
                  onOpenBuild={
                    slideBuild
                      ? () => onOpenBuild(slideBuild.build_id, 'curriculum')
                      : undefined
                  }
                />

                <div className="deck-nav">
                  <button
                    className="button button--ghost"
                    type="button"
                    onClick={() => go(index - 1)}
                    disabled={index === 0}
                  >
                    ← Previous
                  </button>
                  <button
                    className="button button--primary"
                    type="button"
                    onClick={() => go(index + 1)}
                    disabled={index === detail.slides.length - 1}
                  >
                    Next →
                  </button>
                </div>
              </section>

              <aside className="session-sidebar" aria-label="Assistance">
                <AssistantPanel
                  context={`Session ${sessionNumber} · Slide ${index + 1} · ${
                    buildForSlide?.title ?? 'No guided build'
                  }`}
                  prompts={prompts}
                />
              </aside>
            </div>
          ) : (
            <div className="session-workspace">
              <section className="slide-board" aria-label="Session board">
                {detail.slides.map((slide, slideIndex) => (
                  <button
                    className={`slide-tile ${slideIndex === index ? 'slide-tile--active' : ''}`}
                    key={slide.number}
                    type="button"
                    onClick={() => {
                      setIndex(slideIndex)
                      setView('deck')
                    }}
                  >
                    <span className="slide-tile__top">
                      <span>
                        {slideEmoji(slide.kind)}{' '}
                        {slide.kind.replaceAll('_', ' ')}
                      </span>
                      <span>{slide.number}</span>
                    </span>
                    <strong>{slide.title}</strong>
                    <span>{slide.bullets.length} prompts</span>
                  </button>
                ))}
              </section>
              <aside className="session-sidebar" aria-label="Assistance">
                <AssistantPanel
                  context={`Session ${sessionNumber} · Board · ${
                    buildForSlide?.title ?? 'No guided build'
                  }`}
                  prompts={prompts}
                />
              </aside>
            </div>
          )}

          {notebookPage !== null ? (
            <Notebook sessionNumber={sessionNumber} page={notebookPage} />
          ) : null}

          {detail.supplemental_builds.length > 0 ? (
            <details className="supplement-drawer">
              <summary>
                <span>
                  <span className="card-kicker">🎁 Additional Fun Build</span>
                  <strong>Four extra builds for this session</strong>
                </span>
                <span className="count-pill">
                  {detail.supplemental_builds.length} builds
                </span>
              </summary>
              <p className="lede">
                Each card opens its build board with the instruction page
                loaded. Notebook pages stay with the session slides.
              </p>
              <div className="supplement-grid">
                {detail.supplemental_builds.map((build) => (
                  <button
                    className="game-build-card"
                    key={build.build_id}
                    type="button"
                    onClick={() =>
                      onOpenBuild(build.build_id, 'curriculum')
                    }
                  >
                    <span className="game-build-card__top">
                      <span>{build.group ?? 'fun'}</span>
                      <span>{build.page_count ?? ''}</span>
                    </span>
                    <strong>{build.title}</strong>
                    <span>Open build board →</span>
                  </button>
                ))}
              </div>
            </details>
          ) : null}
        </>
      ) : null}

      {projector && current ? (
        <Projector slide={current} onExit={() => setProjector(false)} />
      ) : null}
    </main>
  )
}
