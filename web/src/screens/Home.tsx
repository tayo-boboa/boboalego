import { modeLabel, type Session } from '../api'

type HomeProps = {
  session: Session
  onSwitch: () => void
  onSessions: () => void
  onGameLab: () => void
  onAsk: () => void
}

export default function Home({
  session,
  onSwitch,
  onSessions,
  onGameLab,
  onAsk,
}: HomeProps) {
  const visitor = session.account === 'visitor'
  const name = session.member?.nickname ?? 'visitor'

  return (
    <main className="site-width home-main">
      <section className="home-hero" aria-labelledby="home-title">
        <div>
          <p className="eyebrow">
            <span className="eyebrow-dot" aria-hidden="true" />
            {visitor ? 'Visitor mode' : session.team.name}
          </p>
          <h1 id="home-title">Welcome, {name}.</h1>
          <p className="lede">
            {visitor
              ? 'Choose the curriculum board or build a game in the lab. Team avatars, profiles, and saved work stay private.'
              : 'Choose a session board or build something in the Game Lab.'}
          </p>
        </div>

        <div className="account-strip">
          <span
            className={`avatar-mark avatar-mark--${
              visitor ? 'visitor' : (session.member?.avatar ?? 'leaf')
            }`}
            aria-hidden="true"
          >
            {visitor
              ? 'V'
              : (session.member?.nickname.slice(0, 1).toUpperCase() ?? '?')}
          </span>
          <div>
            <strong>{visitor ? 'Visitor' : session.member?.nickname}</strong>
            <span>
              {visitor ? 'No profile or saved work' : modeLabel(session.mode)}
            </span>
          </div>
          <button className="button button--quiet" type="button" onClick={onSwitch}>
            {visitor ? 'Leave visitor mode' : 'Switch avatar'}
          </button>
        </div>
      </section>

      <section className="category-grid" aria-label="Main categories">
        <button
          className="category-card category-card--sessions"
          type="button"
          onClick={onSessions}
        >
          <span className="category-card__emoji" aria-hidden="true">
            🌳
          </span>
          <span className="category-card__body">
            <span className="card-kicker">01 · Curriculum</span>
            <strong className="category-card__title--long">
              BIOGLOW Curriculum 2026/27
            </strong>
            <span>
              10 sessions of slide decks, build boards, and Voice AI
              assistance — or improvise your own build.
            </span>
          </span>
          <span className="category-card__arrow" aria-hidden="true">
            →
          </span>
        </button>

        <button
          className="category-card category-card--games"
          type="button"
          onClick={onGameLab}
        >
          <span className="category-card__emoji" aria-hidden="true">
            🎮
          </span>
          <span className="category-card__body">
            <span className="card-kicker">02 · Free-style</span>
            <strong>Game Lab</strong>
            <span>
              Describe a game, choose a build, and open the same build board
              with parts.
            </span>
          </span>
          <span className="category-card__arrow" aria-hidden="true">
            →
          </span>
        </button>

        <button
          className="category-card category-card--ask"
          type="button"
          onClick={onAsk}
        >
          <span className="category-card__emoji" aria-hidden="true">
            🎙️
          </span>
          <span className="category-card__body">
            <span className="card-kicker">03 · Ask</span>
            <strong>Ask</strong>
            <span>
              Hold the mic or type a question and hear a grounded answer.
            </span>
          </span>
          <span className="category-card__arrow" aria-hidden="true">
            →
          </span>
        </button>
      </section>

      {visitor ? (
        <section className="access-panel" aria-labelledby="visitor-access-title">
          <div>
            <p className="eyebrow eyebrow--light">Visitor access</p>
            <h2 id="visitor-access-title">Explore without the team record.</h2>
            <p>
              Visitor mode is for guests and siblings who want to see how the
              session works. It does not create an avatar, profile, or project.
            </p>
          </div>
          <div className="access-lists">
            <div>
              <h3>You can open</h3>
              <ul>
                <li>Session boards</li>
                <li>Games</li>
                <li>Builds</li>
                <li>Ask</li>
              </ul>
            </div>
            <div>
              <h3>Private to the team</h3>
              <ul>
                <li>Avatars</li>
                <li>Profiles</li>
                <li>Saved projects</li>
              </ul>
            </div>
          </div>
        </section>
      ) : (
        <section className="quick-panel" aria-labelledby="quick-title">
          <div>
            <p className="eyebrow">Also ready</p>
            <h2 id="quick-title">The rest of the club.</h2>
          </div>
          <div className="quick-grid">
            <article className="quick-card">
              <span>Our Projects</span>
              <p>
                Approved projects stay on this laptop and can be recalled in
                Ask.
              </p>
            </article>
          </div>
        </section>
      )}
    </main>
  )
}
