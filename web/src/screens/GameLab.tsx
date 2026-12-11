import { useEffect, useState } from 'react'
import {
  ApiRequestError,
  getBuilds,
  planGame,
  type BuildRef,
  type GameAlternativeApproach,
  type GameBuildPlan,
  type GameComponent,
  type GameHouseholdConversion,
  type GamePart,
  type GamePlanChoice,
  type GamePlanQuestion,
  type GameStrategy,
} from '../api'

type GameLabProps = {
  onBack: () => void
  onOpenBuild: (buildId: string, mode: 'curriculum' | 'game') => void
}

const IDEA_KEY = 'bioglow.gameIdea'

function errorMessage(error: unknown): string {
  if (error instanceof ApiRequestError) {
    return error.message
  }
  return 'The game planner could not finish. Try again.'
}

function reviewLabel(state: GameBuildPlan['review_state']): string {
  if (state === 'approved') {
    return 'Approved'
  }
  if (state === 'grounded') {
    return 'Grounded in build guides'
  }
  if (state === 'needs_coach_review') {
    return 'Coach check needed'
  }
  return 'One question to go'
}

function strategyLabel(strategy: GameStrategy): string {
  if (strategy === 'split') {
    return 'Split into parts'
  }
  if (strategy === 'simple') {
    return 'Simple first try'
  }
  if (strategy === 'bigger') {
    return 'Bigger game'
  }
  return 'Closest build + add-ons'
}

function partStateLabel(state: GamePart['state']): string {
  if (state === 'ready') {
    return 'ready'
  }
  if (state === 'household') {
    return 'household swap'
  }
  if (state === 'missing') {
    return 'missing'
  }
  return 'check stock'
}

function componentKey(component: GameComponent): string {
  return component.role === 'core' ? 'core' : component.role
}

function PlanPartRow({ part }: { part: GamePart }) {
  return (
    <li className={`plan-part plan-part--${part.state}`}>
      {part.image_url ? (
        <img
          className="plan-part__image"
          src={part.image_url}
          alt=""
          loading="lazy"
        />
      ) : (
        <span className="plan-part__image plan-part__image--empty" />
      )}
      <span className="plan-part__state">{partStateLabel(part.state)}</span>
      <span>
        {part.quantity > 1 ? `${part.quantity}× ` : ''}
        {part.name}
        {part.color ? ` · ${part.color.replaceAll('_', ' ')}` : ''}
      </span>
      {part.household_label ? (
        <span className="plan-part__swap">
          swap: {part.household_label}
        </span>
      ) : null}
    </li>
  )
}

function HouseholdCard({
  conversion,
}: {
  conversion: GameHouseholdConversion
}) {
  return (
    <div className={`plan-household-card ${conversion.needed ? 'is-needed' : ''}`}>
      <div className="plan-household-card__top">
        <strong>{conversion.label}</strong>
        <span>
          {conversion.needed ? 'needed for' : 'optional for'} {conversion.for_part}
        </span>
      </div>
      <ol className="plan-household-steps">
        {conversion.steps.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      {conversion.tools.length > 0 ? (
        <p className="plan-household-meta">
          Tools: {conversion.tools.join(', ')} · age floor: {conversion.age_floor}
        </p>
      ) : (
        <p className="plan-household-meta">Age floor: {conversion.age_floor}</p>
      )}
      {conversion.hazards.length > 0 ? (
        <p className="plan-household-meta plan-household-meta--warn">
          {conversion.hazards.join(' · ')}
        </p>
      ) : null}
      {conversion.limits.length > 0 ? (
        <p className="plan-household-meta">
          Limits: {conversion.limits.join(' · ')}
        </p>
      ) : null}
    </div>
  )
}

function ComponentCard({
  component,
  expanded,
  onToggle,
  onPickAlternative,
}: {
  component: GameComponent
  expanded: boolean
  onToggle: () => void
  onPickAlternative: (component: GameComponent, buildId: string) => void
}) {
  const ready = component.parts.filter((part) => part.state === 'ready').length
  const missing = component.parts.filter((part) => part.state === 'missing').length
  return (
    <article
      className={`plan-component ${expanded ? 'is-open' : ''} plan-component--${component.review_state}`}
    >
      <button
        type="button"
        className="plan-component__head"
        onClick={onToggle}
        aria-expanded={expanded}
      >
        <span className="plan-component__role">{component.role_label}</span>
        <strong>{component.title}</strong>
        <span className="plan-component__meta">
          pages {component.pages.join(', ')} · {component.steps.length} steps ·{' '}
          {ready}/{component.parts.length} parts ready
          {missing > 0 ? ` · ${missing} missing` : ''}
        </span>
        <span className="plan-component__caret" aria-hidden="true">
          {expanded ? '−' : '+'}
        </span>
      </button>

      {expanded ? (
        <div className="plan-component__body">
          <p className="plan-component__why">{component.why}</p>

          <div className="plan-component__grid">
            <section>
              <h4>Parts</h4>
              <ul className="plan-parts">
                {component.parts.map((part) => (
                  <PlanPartRow
                    key={`${part.part_id}-${part.name}-${part.color}`}
                    part={part}
                  />
                ))}
              </ul>
            </section>
            <section>
              <h4>Build steps</h4>
              <ol className="plan-steps">
                {component.steps.map((step) => (
                  <li key={step.step_id}>
                    <div className="plan-step__body">
                      <span>{step.instruction}</span>
                      <small>Check: {step.verification}</small>
                    </div>
                    {step.image_url ? (
                      <img
                        className="plan-step__image"
                        src={step.image_url}
                        alt=""
                        loading="lazy"
                      />
                    ) : null}
                  </li>
                ))}
              </ol>
            </section>
          </div>

          {component.household.length > 0 ? (
            <section className="plan-component__section">
              <h4>Household swaps</h4>
              <div className="plan-household-list">
                {component.household.map((conversion) => (
                  <HouseholdCard
                    key={`${conversion.household_id}-${conversion.for_part}`}
                    conversion={conversion}
                  />
                ))}
              </div>
            </section>
          ) : null}

          {component.alternatives.length > 0 ? (
            <section className="plan-component__section">
              <h4>Another reviewed way</h4>
              <div className="plan-alternative-builds">
                {component.alternatives.map((alternative) => (
                  <button
                    key={alternative.build_id}
                    type="button"
                    className="plan-alternative-build"
                    onClick={() => onPickAlternative(component, alternative.build_id)}
                  >
                    <strong>{alternative.title}</strong>
                    <span>
                      pages {alternative.pages.join(', ')} ·{' '}
                      {alternative.missing_parts} missing
                    </span>
                  </button>
                ))}
              </div>
            </section>
          ) : null}

        </div>
      ) : null}
    </article>
  )
}

export default function GameLab({ onBack, onOpenBuild }: GameLabProps) {
  const [builds, setBuilds] = useState<BuildRef[]>([])
  const [idea, setIdea] = useState('')
  const [plan, setPlan] = useState<GameBuildPlan | null>(null)
  const [reply, setReply] = useState('')
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [selectedBuilds, setSelectedBuilds] = useState<Record<string, string>>({})
  const [strategy, setStrategy] = useState<GameStrategy | undefined>()
  const [searching, setSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showThinking, setShowThinking] = useState(false)
  const [expanded, setExpanded] = useState<string | null>(null)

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

  async function runPlan(
    nextAnswers: Record<string, string> = answers,
    nextStrategy: GameStrategy | undefined = strategy,
    nextSelected: Record<string, string> = selectedBuilds,
    approved = false,
  ) {
    if (!idea.trim()) {
      setError('Describe the game first.')
      return
    }
    setSearching(true)
    setError(null)
    const ideaChanged = plan !== null && plan.idea.trim() !== idea.trim()
    const usedAnswers = ideaChanged ? {} : nextAnswers
    const usedSelected = ideaChanged ? {} : nextSelected
    const usedStrategy = ideaChanged ? undefined : nextStrategy
    if (ideaChanged) {
      setAnswers({})
      setSelectedBuilds({})
      setStrategy(undefined)
    }
    try {
      const response = await planGame({
        text: idea.trim(),
        answers: usedAnswers,
        strategy: usedStrategy,
        selected_builds: usedSelected,
        approved,
      })
      setPlan(response.plan)
      setReply(response.reply)
      setAnswers(response.plan.answers)
      setExpanded(
        (current) =>
          current ??
          response.plan.components[0]?.component_id ??
          null,
      )
      if (!approved) {
        setStrategy(undefined)
      }
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setSearching(false)
    }
  }

  function answer(question: GamePlanQuestion, choice: GamePlanChoice) {
    const nextAnswers = {
      ...answers,
      [question.question_id]: choice.value,
    }
    setAnswers(nextAnswers)
    if (question.question_id === 'strategy') {
      setStrategy(choice.value as GameStrategy)
      void runPlan(nextAnswers, choice.value as GameStrategy)
      return
    }
    void runPlan(nextAnswers, strategy)
  }

  function chooseApproach(approach: GameAlternativeApproach) {
    setStrategy(approach.strategy)
    void runPlan(
      { ...answers, strategy: approach.strategy },
      approach.strategy,
    )
  }

  function pickAlternative(component: GameComponent, buildId: string) {
    const key = componentKey(component)
    const next = { ...selectedBuilds, [key]: buildId }
    setSelectedBuilds(next)
    void runPlan(answers, strategy, next)
  }

  function approve() {
    void runPlan(answers, strategy, selectedBuilds, true)
  }

  function reset() {
    setPlan(null)
    setReply('')
    setAnswers({})
    setSelectedBuilds({})
    setStrategy(undefined)
    setError(null)
    setExpanded(null)
  }

  const titleById = new Map(
    (plan?.components ?? []).map((component) => [component.component_id, component.title]),
  )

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
            Describe the game you want. I will parse the action, retrieve real
            build steps, and put the parts together before we build.
          </p>
        </div>
      </section>

      <section className="idea-panel" aria-labelledby="idea-title">
        <div>
          <p className="eyebrow">Your idea</p>
          <h2 id="idea-title">What should the game do?</h2>
          <p>
            Write in your own words. The planner turns your idea into component
            jobs, sends a focused query for each job, and keeps every part
            grounded in a reviewed build.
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
          placeholder="A game that picks up a dead animal and takes it to the vet…"
          rows={5}
        />
        <div className="plan-idea-actions">
          <button
            className="button button--primary"
            type="button"
            onClick={() => void runPlan()}
            disabled={searching}
          >
            {searching
              ? 'Planning…'
              : plan
                ? 'Update my plan'
                : 'Plan my game'}
          </button>
          {plan ? (
            <button
              className="button button--quiet"
              type="button"
              onClick={reset}
              disabled={searching}
            >
              Start over
            </button>
          ) : null}
        </div>
      </section>

      {error ? (
        <p className="error-banner" role="alert">
          {error}
        </p>
      ) : null}

      {reply ? (
        <p className="plan-reply" role="status">
          <span aria-hidden="true">🤖</span> {reply}
        </p>
      ) : null}

      {plan ? (
        <section
          className={`game-plan ${searching ? 'is-busy' : ''}`}
          aria-labelledby="game-plan-title"
          aria-busy={searching}
        >
          <header className="game-plan__header">
            <div>
              <p className="eyebrow">Game build plan</p>
              <h2 id="game-plan-title">{plan.title}</h2>
              <p>{plan.summary}</p>
              <p className="game-plan__goal">{plan.goal}</p>
            </div>
            <div className="plan-badges">
              <span className={`plan-badge plan-badge--${plan.review_state}`}>
                {reviewLabel(plan.review_state)}
              </span>
              <span className="plan-badge">{strategyLabel(plan.strategy)}</span>
              <span className="plan-badge">
                {plan.components.length} component
                {plan.components.length === 1 ? '' : 's'}
              </span>
            </div>
          </header>

          <div className="plan-toolbar">
            <button
              type="button"
              className="button button--quiet"
              onClick={() => setShowThinking((value) => !value)}
              aria-expanded={showThinking}
            >
              {showThinking ? 'Hide my thinking' : 'Show how I read your idea'}
            </button>
            {plan.citations.length > 0 ? (
              <span className="plan-citations">
                Sources: {plan.citations.join(' · ')}
              </span>
            ) : null}
          </div>

          {showThinking ? (
            <div className="plan-thinking">
              <h3>How I read the request</h3>
              <ul>
                {plan.intent.notes.map((note) => (
                  <li key={note}>{note}</li>
                ))}
              </ul>
              <h3>What I sent to the build library</h3>
              <div className="plan-query-list">
                {plan.intent.queries.map((query) => (
                  <div className="plan-query" key={query.query_id}>
                    <strong>{query.role}</strong>
                    <code>{query.text}</code>
                    <span>{query.expected_builds.join(' · ') || 'no match'}</span>
                  </div>
                ))}
              </div>
              <h3>Why this plan</h3>
              <ol>
                {plan.reasoning.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ol>
            </div>
          ) : null}

          <div className="plan-components">
            {plan.components.map((component) => (
              <ComponentCard
                key={component.component_id}
                component={component}
                expanded={expanded === component.component_id}
                onToggle={() =>
                  setExpanded((value) =>
                    value === component.component_id
                      ? null
                      : component.component_id,
                  )
                }
                onPickAlternative={pickAlternative}
              />
            ))}
          </div>

          {plan.integration_steps.length > 0 ? (
            <section className="plan-integration" aria-labelledby="joins-title">
              <div className="section-heading">
                <p className="eyebrow">Joins to test</p>
                <h3 id="joins-title">The guides do not show these joins.</h3>
              </div>
              <p className="plan-note">
                These are proposals, not build-guide steps. Try them slowly and
                ask a coach to check the balance before play.
              </p>
              <div className="plan-integration-list">
                {plan.integration_steps.map((step) => (
                  <article className="plan-integration-step" key={step.step_id}>
                    <span className="plan-step-badge">Coach check</span>
                    <p>{step.instruction}</p>
                    <small>Check: {step.verification}</small>
                    <div className="plan-connect-row">
                      {step.connects.map((id) => (
                        <span key={id}>{titleById.get(id) ?? id}</span>
                      ))}
                    </div>
                    <p className="plan-step-why">{step.why}</p>
                  </article>
                ))}
              </div>
            </section>
          ) : null}

          {plan.next_question ? (
            <section className="plan-question" aria-labelledby="plan-question-title">
              <p className="eyebrow">One question at a time</p>
              <h3 id="plan-question-title">{plan.next_question.prompt}</h3>
              <p>{plan.next_question.why}</p>
              <div className="plan-choices">
                {plan.next_question.choices.map((choice) => (
                  <button
                    className="plan-choice"
                    key={choice.choice_id}
                    type="button"
                    onClick={() => answer(plan.next_question as GamePlanQuestion, choice)}
                    disabled={searching}
                  >
                    <strong>{choice.label}</strong>
                    <span>{choice.description}</span>
                  </button>
                ))}
              </div>
            </section>
          ) : null}

          {plan.questions.filter((question) => question.answer).length > 0 ? (
            <details className="plan-answers">
              <summary>Your choices</summary>
              <ul>
                {plan.questions
                  .filter((question) => question.answer)
                  .map((question) => (
                    <li key={question.question_id}>
                      <span>{question.prompt}</span>
                      <strong>{question.answer}</strong>
                    </li>
                  ))}
              </ul>
            </details>
          ) : null}

          {plan.alternatives.length > 0 ? (
            <section className="plan-alternatives" aria-labelledby="alternatives-title">
              <div className="section-heading">
                <p className="eyebrow">Try another way</p>
                <h3 id="alternatives-title">A different approach is allowed.</h3>
              </div>
              <div className="plan-alternative-approaches">
                {plan.alternatives.map((approach) => (
                  <button
                    className="plan-approach"
                    key={approach.approach_id}
                    type="button"
                    onClick={() => chooseApproach(approach)}
                    disabled={searching || approach.strategy === plan.strategy}
                  >
                    <strong>{approach.title}</strong>
                    <span>{approach.summary}</span>
                    <small>{approach.when_to_use}</small>
                  </button>
                ))}
              </div>
            </section>
          ) : null}

          <section className="plan-notes">
            <div>
              <h3>Safety</h3>
              <ul>
                {plan.safety.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <h3>Keep in mind</h3>
              <ul>
                {plan.caveats.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </section>

          <div className="plan-approve">
            {plan.approved ? (
              <>
                <p className="plan-approved">
                  Approved. Open a component build board when you are ready.
                </p>
                <div className="plan-open-buttons">
                  {plan.components.map((component) => (
                    <button
                      className="button button--primary"
                      key={component.component_id}
                      type="button"
                      onClick={() => onOpenBuild(component.build_id, 'game')}
                    >
                      Open {component.title} build board →
                    </button>
                  ))}
                </div>
              </>
            ) : (
              <>
                <button
                  className="button button--primary"
                  type="button"
                  onClick={approve}
                  disabled={!plan.can_approve || searching}
                >
                  {searching ? 'Approving…' : 'Approve and build'}
                </button>
                <p>
                  {plan.can_approve
                    ? 'Approval locks the plan. You can still start over.'
                    : 'Answer the next question before approving.'}
                </p>
              </>
            )}
          </div>
        </section>
      ) : null}

      <section className="areas" aria-labelledby="game-builds-title">
        <div className="section-heading">
          <p className="eyebrow">Build boards</p>
          <h2 id="game-builds-title">
            {plan ? 'Or open a real build directly.' : 'Choose a real build.'}
          </h2>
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
