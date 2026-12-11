import { useEffect, useMemo, useState } from 'react'
import {
  ApiRequestError,
  getBuilds,
  type BuildRef,
} from '../api'

type BuildLibraryProps = {
  onBack: () => void
  onOpenBuild: (buildId: string) => void
}

const GROUP_ORDER = [
  'P1',
  'P2',
  'P3',
  'addition',
  'extra',
  'book2',
  'other',
] as const

const GROUP_LABELS: Record<string, string> = {
  P1: 'Core builds',
  P2: 'Skill builders',
  P3: 'Challenge builds',
  addition: 'Add-ons',
  extra: 'Curriculum extras',
  book2: 'Book 2 models',
  other: 'More builds',
}

function groupFor(build: BuildRef): string {
  if (build.kind === 'book2' || build.role === 'book2') {
    return 'book2'
  }
  if (build.group && build.group in GROUP_LABELS) {
    return build.group
  }
  return 'other'
}

export default function BuildLibrary({
  onBack,
  onOpenBuild,
}: BuildLibraryProps) {
  const [builds, setBuilds] = useState<BuildRef[]>([])
  const [query, setQuery] = useState('')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getBuilds()
      .then((items) => {
        if (!cancelled) {
          setBuilds(items)
        }
      })
      .catch((caught) => {
        if (!cancelled) {
          setError(
            caught instanceof ApiRequestError
              ? caught.message
              : 'The build library could not load.',
          )
        }
      })
    return () => {
      cancelled = true
    }
  }, [])

  const groups = useMemo(() => {
    const needle = query.trim().toLowerCase()
    const filtered = builds.filter((build) => {
      if (!needle) {
        return true
      }
      return `${build.title} ${build.build_id} ${build.group ?? ''}`
        .toLowerCase()
        .includes(needle)
    })
    const grouped = new Map<string, BuildRef[]>()
    for (const build of filtered) {
      const key = groupFor(build)
      grouped.set(key, [...(grouped.get(key) ?? []), build])
    }
    return GROUP_ORDER.filter((key) => grouped.has(key)).map((key) => ({
      key,
      label: GROUP_LABELS[key],
      builds: grouped.get(key) ?? [],
    }))
  }, [builds, query])

  return (
    <main className="screen-width home-main build-library">
      <section className="screen-heading">
        <div>
          <button className="back-link" type="button" onClick={onBack}>
            ← Game Lab
          </button>
          <p className="eyebrow">Build library</p>
          <h1>Every reviewed build board.</h1>
          <p className="lede">
            Supplemental builds live here so the Game Lab stays focused on the
            plan. Search by name, then open the board you need.
          </p>
        </div>
        <div className="library-search">
          <label className="field" htmlFor="build-search">
            <span>Find a build</span>
          </label>
          <input
            id="build-search"
            className="input"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search builds…"
            autoComplete="off"
          />
        </div>
      </section>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {!error && builds.length === 0 ? (
        <p className="empty-state" role="status">
          Loading build boards…
        </p>
      ) : null}

      {!error && builds.length > 0 && groups.length === 0 ? (
        <p className="empty-state" role="status">
          No build matches “{query}”. Try a shorter name.
        </p>
      ) : null}

      {groups.map((group) => (
        <section
          className="library-group"
          key={group.key}
          aria-labelledby={`library-${group.key}`}
        >
          <div className="library-group__head">
            <h2 id={`library-${group.key}`}>{group.label}</h2>
            <span>{group.builds.length} builds</span>
          </div>
          <div className="game-build-grid">
            {group.builds.map((build) => (
              <button
                className="game-build-card"
                key={build.build_id}
                type="button"
                onClick={() => onOpenBuild(build.build_id)}
              >
                <span className="game-build-card__top">
                  <span>{build.kind === 'book2' ? 'Book 2' : 'Build board'}</span>
                  <span>{build.page_count ?? ''}</span>
                </span>
                <strong>{build.title}</strong>
                <span>
                  {build.page_count
                    ? `${build.page_count} pages · open board →`
                    : 'Open board →'}
                </span>
              </button>
            ))}
          </div>
        </section>
      ))}
    </main>
  )
}
