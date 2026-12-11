import { useEffect, useState } from 'react'
import {
  ApiRequestError,
  describeGameIdea,
  getBuilds,
  type BuildRef,
  type GameCandidate,
} from '../api'

type GameLabProps = {
  onBack: () => void
  onOpenBuild: (buildId: string, mode: 'curriculum' | 'game') => void
}

const IDEA_KEY = 'bioglow.gameIdea'

export default function GameLab({ onBack, onOpenBuild }: GameLabProps) {
  const [builds, setBuilds] = useState<BuildRef[]>([])
  const [idea, setIdea] = useState('')
  const [candidates, setCandidates] = useState<GameCandidate[]>([])
  const [searching, setSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setIdea(localStorage.getItem(IDEA_KEY) ?? '')
    getBuilds()
      .then(setBuilds)
      .catch((caught) => {
        setError(
          caught instanceof ApiRequestError
            ? caught.message
            : 'Builds could not load.',
        )
      })
  }, [])

  function updateIdea(value: string) {
    setIdea(value)
    localStorage.setItem(IDEA_KEY, value)
  }

  async function findBuilds() {
    if (!idea.trim()) {
      setError('Describe the game first.')
      return
    }
    setSearching(true)
    setError(null)
    try {
      setCandidates(await describeGameIdea(idea.trim()))
    } catch (caught) {
      setError(
        caught instanceof ApiRequestError
          ? caught.message
          : 'The game matcher could not run.',
      )
    } finally {
      setSearching(false)
    }
  }

  return (
    <main className="screen-width home-main">
      <section className="screen-heading">
        <div>
          <button className="back-link" type="button" onClick={onBack}>
            ← Home
          </button>
          <p className="eyebrow">Free-style</p>
          <h1>Game Lab</h1>
          <p className="lede">
            Describe the game you want to make, then open a build board. The
            build keeps its real pages and parts.
          </p>
        </div>
      </section>

      <section className="idea-panel" aria-labelledby="idea-title">
        <div>
          <p className="eyebrow">Your idea</p>
          <h2 id="idea-title">What should the game do?</h2>
          <p>
            Write in your own words. The Build Lab matches your idea to reviewed
            build instructions and real parts.
          </p>
        </div>
        <label className="field" htmlFor="game-idea">
          <span>Game description</span>
        </label>
        <textarea
          id="game-idea"
          className="idea-input"
          value={idea}
          onChange={(event) => updateIdea(event.target.value)}
          placeholder="A game that picks up friends from school…"
          rows={5}
        />
        <button
          className="button button--primary"
          type="button"
          onClick={() => void findBuilds()}
          disabled={searching}
        >
          {searching ? 'Matching builds…' : 'Find matching builds'}
        </button>
      </section>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {candidates.length > 0 ? (
        <section className="areas" aria-labelledby="suggested-title">
          <div className="section-heading">
            <p className="eyebrow">Build Lab suggestions</p>
            <h2 id="suggested-title">Closest grounded builds.</h2>
          </div>
          <div className="game-build-grid">
            {candidates.map((candidate) => (
              <button
                className="game-build-card game-build-card--suggested"
                key={candidate.candidate_id}
                type="button"
                onClick={() => onOpenBuild(candidate.build_id, 'game')}
              >
                <span className="game-build-card__top">
                  <span>{candidate.matched_families.join(' · ') || 'build'}</span>
                  <span>{candidate.steps} steps</span>
                </span>
                <strong>{candidate.title}</strong>
                <span>
                  {candidate.matched_capabilities.join(', ')} · open build board →
                </span>
              </button>
            ))}
          </div>
        </section>
      ) : null}

      <section className="areas" aria-labelledby="game-builds-title">
        <div className="section-heading">
          <p className="eyebrow">Build boards</p>
          <h2 id="game-builds-title">Choose a real build.</h2>
        </div>
        <div className="game-build-grid">
          {builds.map((build) => (
            <button
              className="game-build-card"
              key={build.build_id}
              type="button"
              onClick={() => onOpenBuild(build.build_id, 'game')}
            >
              <span className="game-build-card__top">
                <span>{build.group ?? build.role}</span>
                <span>{build.page_count ?? ''}</span>
              </span>
              <strong>{build.title}</strong>
              <span>Open build board →</span>
            </button>
          ))}
        </div>
      </section>
    </main>
  )
}
