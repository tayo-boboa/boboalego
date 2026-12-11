import { ageLabel, modeLabel, type Session } from '../api'

type HomeProps = {
  session: Session
  onSwitch: () => void
}

type HomeCard = {
  number: string
  title: string
  body: string
  badge: string
  tone: 'leaf' | 'sky' | 'sun' | 'ink'
}

function cardsFor(session: Session): HomeCard[] {
  const visitor = session.account === 'visitor'
  return [
    {
      number: '01',
      title: 'Today',
      body: visitor
        ? 'Session boards, games, and builds.'
        : 'The current session, deck, and board.',
      badge: visitor ? 'Visitor access' : 'Team member',
      tone: 'leaf',
    },
    {
      number: '02',
      title: 'Ask',
      body: 'Hold the mic or type a question about the build.',
      badge: 'Coming next',
      tone: 'sky',
    },
    {
      number: '03',
      title: 'Idea Lab',
      body: visitor
        ? 'Explore project ideas without saving to the team.'
        : 'Find a project idea and make it your own.',
      badge: 'Coming next',
      tone: 'sun',
    },
    visitor
      ? {
          number: '04',
          title: 'Builds',
          body: 'Open session builds and game plans.',
          badge: 'Visitor access',
          tone: 'ink',
        }
      : {
          number: '04',
          title: 'Our Projects',
          body: 'Saved work from the team, ready to revisit.',
          badge: 'Private to team',
          tone: 'ink',
        },
  ]
}

export default function Home({ session, onSwitch }: HomeProps) {
  const visitor = session.account === 'visitor'
  const name = session.member?.nickname ?? 'visitor'
  const cards = cardsFor(session)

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
              ? 'Explore the session boards, games, and builds. The team’s avatars, profiles, and saved work stay private.'
              : 'Pick up where the team left off, or find a build to make your own.'}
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

      <section className="areas" aria-labelledby="home-areas-title">
        <div className="section-heading">
          <p className="eyebrow">The four doors</p>
          <h2 id="home-areas-title">
            {visitor ? 'What visitors can open.' : 'Everything starts here.'}
          </h2>
        </div>
        <div className="area-grid">
          {cards.map((card) => (
            <article
              className={`area-card area-card--${card.tone}`}
              key={card.title}
            >
              <div className="area-card__top">
                <span className="area-card__number">{card.number}</span>
                <span className="area-card__badge">{card.badge}</span>
              </div>
              <h3>{card.title}</h3>
              <p>{card.body}</p>
            </article>
          ))}
        </div>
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
        <section className="foundation-panel" aria-labelledby="member-note-title">
          <div className="foundation-copy">
            <p className="eyebrow eyebrow--light">Your session</p>
            <h2 id="member-note-title">Ready for the first board.</h2>
            <p>
              Your avatar and mode are set. The deck and board views arrive with
              T-021; this entry flow already carries the profile the rest of the
              app will use.
            </p>
          </div>
          <dl className="check-grid">
            <div>
              <dt>Avatar</dt>
              <dd>{session.member?.nickname}</dd>
            </div>
            <div>
              <dt>Mode</dt>
              <dd>{modeLabel(session.mode)}</dd>
            </div>
            <div>
              <dt>Age band</dt>
              <dd>
                {session.age_band ? ageLabel(session.age_band) : 'Visitor'}
              </dd>
            </div>
            <div>
              <dt>Team</dt>
              <dd>{session.team.name}</dd>
            </div>
          </dl>
        </section>
      )}
    </main>
  )
}
