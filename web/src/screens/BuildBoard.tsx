import { useEffect, useState } from 'react'
import {
  ApiRequestError,
  getBuild,
  type BuildDetail,
  type Mode,
} from '../api'
import BuildAssistant from '../components/BuildAssistant'
import PageReader from '../components/PageReader'

type BuildBoardProps = {
  buildId: string
  mode: 'curriculum' | 'game'
  ageMode: Mode
  onBack: () => void
}

export default function BuildBoard({
  buildId,
  mode,
  ageMode,
  onBack,
}: BuildBoardProps) {
  const [build, setBuild] = useState<BuildDetail | null>(null)
  const [selected, setSelected] = useState(0)
  const [asset, setAsset] = useState<'page' | 'illustration'>('page')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    setBuild(null)
    setSelected(0)
    setAsset('page')
    setError(null)
    getBuild(buildId)
      .then((item) => {
        if (!cancelled) {
          setBuild(item)
          const firstStep = item.pages.findIndex(
            (candidate) => candidate.kind === 'step',
          )
          setSelected(firstStep >= 0 ? firstStep : 0)
        }
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(
            caught instanceof ApiRequestError
              ? caught.message
              : 'That build board could not load.',
          )
        }
      })
    return () => {
      cancelled = true
    }
  }, [buildId])

  const page = build?.pages[selected] ?? null
  const illustration =
    page?.illustration_url ?? build?.illustration_url ?? null

  return (
    <main className="screen-width home-main">
      <section className="screen-heading">
        <div>
          <button className="back-link" type="button" onClick={onBack}>
            ← Back
          </button>
          <p className="eyebrow">
            {mode === 'game' ? 'Game Lab build' : 'Curriculum build'}
          </p>
          <h1>{build?.title ?? 'Build board'}</h1>
          <p className="lede">
            {build
              ? `${build.pages.length} pages · ${build.parts.length} listed parts`
              : 'Loading the reviewed build pages…'}
          </p>
        </div>
        <div className="screen-actions">
          {illustration ? (
            <div className="segmented" role="group" aria-label="Build media">
              <button
                type="button"
                className={asset === 'page' ? 'is-active' : ''}
                aria-pressed={asset === 'page'}
                onClick={() => setAsset('page')}
              >
                Page
              </button>
              <button
                type="button"
                className={asset === 'illustration' ? 'is-active' : ''}
                aria-pressed={asset === 'illustration'}
                onClick={() => setAsset('illustration')}
              >
                Illustration
              </button>
            </div>
          ) : null}
          {build ? <span className="source-pill">{build.source}</span> : null}
        </div>
      </section>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {build && page ? (
        <>
          <div className="session-workspace">
            <section className="build-main" aria-label="Build page">
              <div className="page-strip" aria-label="Build pages">
                {build.pages.map((item, index) => (
                  <button
                    className={`page-chip ${index === selected ? 'page-chip--active' : ''}`}
                    key={`${item.page}-${index}`}
                    type="button"
                    onClick={() => setSelected(index)}
                  >
                    {item.page}
                  </button>
                ))}
              </div>

              <figure className="build-page">
                {asset === 'illustration' && illustration ? (
                  <PageReader
                    src={illustration}
                    alt={`${build.title} illustration`}
                  />
                ) : page.image_url ? (
                  <PageReader
                    src={page.image_url}
                    fallbackSrc={page.fallback_url}
                    alt={`Build page ${page.page}: ${page.title}`}
                  />
                ) : (
                  <div className="build-page__missing">
                    No page visual is recorded for this page.
                  </div>
                )}
                <figcaption>
                  {asset === 'illustration' && illustration
                    ? `${build.title} illustration`
                    : `Page ${page.page} · ${page.title}`}
                </figcaption>
              </figure>
            </section>

            <aside className="session-sidebar" aria-label="Assistance">
              <BuildAssistant
                buildId={buildId}
                page={page.page}
                ageMode={ageMode}
              />
            </aside>
          </div>

          <details className="parts-drawer">
            <summary>
              <span>
                <span className="card-kicker">🧱 Parts</span>
                <strong>For this build</strong>
              </span>
              <span className="count-pill">{build.parts.length} parts</span>
            </summary>
            {build.parts.length > 0 ? (
              <ul className="parts-list">
                {build.parts.map((part) => (
                  <li key={`${part.part_id}-${part.color}`}>
                    {part.image_url ? (
                      <img
                        className="part-thumb"
                        src={part.image_url}
                        alt=""
                        loading="lazy"
                      />
                    ) : (
                      <span className="part-thumb part-thumb--empty" />
                    )}
                    <span className="part-id">{part.part_id}</span>
                    <span className="part-name">
                      {part.name}
                      {part.color
                        ? ` · ${part.color.replaceAll('_', ' ')}`
                        : ''}
                    </span>
                    <strong>×{part.quantity}</strong>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="empty-state">
                {build.parts_note ?? 'No part list is recorded for this build.'}
              </p>
            )}
          </details>
        </>
      ) : null}
    </main>
  )
}
