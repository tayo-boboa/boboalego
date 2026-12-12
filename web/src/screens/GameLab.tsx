import { useEffect, useRef, useState } from 'react'
import PushToTalkButton from '../components/PushToTalkButton'
import {
  ApiRequestError,
  planGame,
  type GameAlternativeApproach,
  type GameBuildPlan,
  type GameComponent,
  type GameHouseholdConversion,
  type GamePart,
  type GamePlanChoice,
  type GamePlanQuestion,
  type GameStrategy,
} from '../api'
import ThumbFeedback from '../components/ThumbFeedback'

type GameLabProps = {
  onBack: () => void
  onOpenLibrary: () => void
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

function questionApplies(plan: GameBuildPlan, kind: string): boolean {
  const roles = new Set(
    plan.components.flatMap((component) => component.capabilities),
  )
  if (kind === 'load') {
    return roles.has('lift') || roles.has('hold')
  }
  if (kind === 'goal') {
    return roles.has('roll') || roles.has('route') || roles.has('aim')
  }
  if (kind === 'household') {
    return plan.household.some((conversion) => conversion.needed)
  }
  if (kind === 'connection') {
    return plan.integration_steps.length > 0
  }
  return true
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
  highlighted,
  highlightLabel,
  onToggle,
  onPickAlternative,
}: {
  component: GameComponent
  expanded: boolean
  highlighted: boolean
  highlightLabel: string
  onToggle: () => void
  onPickAlternative: (component: GameComponent, buildId: string) => void
}) {
  const ready = component.parts.filter((part) => part.state === 'ready').length
  const missing = component.parts.filter((part) => part.state === 'missing').length
  return (
    <article
      id={`plan-component-${component.component_id}`}
      className={`plan-component ${expanded ? 'is-open' : ''} ${highlighted ? 'is-highlighted' : ''} plan-component--${component.review_state}`}
    >
      {highlighted ? (
        <span className="plan-component__new-badge">{highlightLabel}</span>
      ) : null}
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

export default function GameLab({
  onBack,
  onOpenLibrary,
  onOpenBuild,
}: GameLabProps) {
  const [idea, setIdea] = useState('')
  const [plan, setPlan] = useState<GameBuildPlan | null>(null)
  const [reply, setReply] = useState('')
  const [planRequestId, setPlanRequestId] = useState<string | null>(null)
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [selectedBuilds, setSelectedBuilds] = useState<Record<string, string>>({})
  const [strategy, setStrategy] = useState<GameStrategy | undefined>()
  const [searching, setSearching] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showThinking, setShowThinking] = useState(false)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [highlightId, setHighlightId] = useState<string | null>(null)
  const [highlightLabel, setHighlightLabel] = useState('New in this plan')
  const [editingQuestionId, setEditingQuestionId] = useState<string | null>(
    null,
  )
  const [changeSectionHighlight, setChangeSectionHighlight] = useState(false)
  const [micError, setMicError] = useState<string | null>(null)
  const [listening, setListening] = useState(false)
  const highlightTimer = useRef<number | undefined>(undefined)
  const changeSectionTimer = useRef<number | undefined>(undefined)

  useEffect(() => {
    setIdea(localStorage.getItem(IDEA_KEY) ?? '')
  }, [])

  useEffect(() => {
    return () => {
      if (highlightTimer.current) {
        window.clearTimeout(highlightTimer.current)
      }
      if (changeSectionTimer.current) {
        window.clearTimeout(changeSectionTimer.current)
      }
    }
  }, [])

  function updateIdea(value: string) {
    setIdea(value)
    localStorage.setItem(IDEA_KEY, value)
  }

  function scrollToSection(id: string) {
    document
      .getElementById(id)
      ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  async function runPlan(
    nextAnswers: Record<string, string> = answers,
    nextStrategy: GameStrategy | undefined = strategy,
    nextSelected: Record<string, string> = selectedBuilds,
    approved = false,
    change?: { title: string },
  ) {
    if (!idea.trim()) {
      setError('Describe the game first.')
      return
    }
    setSearching(true)
    setError(null)
    setNotice(null)
    setHighlightId(null)
    const previousComponents = plan?.components ?? []
    const previousIds = new Set(
      previousComponents.map((component) => component.component_id),
    )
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
      setPlanRequestId(response.request_id ?? null)
      setAnswers(response.plan.answers)
      setExpanded(
        (current) =>
          current ??
          response.plan.components[0]?.component_id ??
          null,
      )
      if (change) {
        setChangeSectionHighlight(true)
        if (changeSectionTimer.current) {
          window.clearTimeout(changeSectionTimer.current)
        }
        changeSectionTimer.current = window.setTimeout(
          () => setChangeSectionHighlight(false),
          5000,
        )
        const nextIds = new Set(
          response.plan.components.map((component) => component.component_id),
        )
        const added = response.plan.components.filter(
          (component) => !previousIds.has(component.component_id),
        )
        const removed = previousComponents.filter(
          (component) => !nextIds.has(component.component_id),
        )
        const target =
          added[0] ?? response.plan.components[0] ?? null
        if (target) {
          setExpanded(target.component_id)
          setHighlightId(target.component_id)
          setHighlightLabel(
            added.length > 0 ? 'New in this plan' : 'Plan updated',
          )
          if (highlightTimer.current) {
            window.clearTimeout(highlightTimer.current)
          }
          highlightTimer.current = window.setTimeout(() => {
            setHighlightId(null)
          }, 5000)
        }
        window.setTimeout(() => {
          const section = document.getElementById('plan-choices')
            ? 'plan-choices'
            : 'plan-question'
          scrollToSection(section)
        }, 120)
        if (added.length > 0 && removed.length > 0) {
          setNotice(
            `Added ${added
              .map((component) => component.title)
              .join(', ')} and removed ${removed
              .map((component) => component.title)
              .join(', ')}.`,
          )
        } else if (added.length > 0) {
          setNotice(
            `Added ${added
              .map((component) => component.title)
              .join(', ')}. We jumped you to the new part.`,
          )
        } else if (removed.length > 0) {
          setNotice(
            `Removed ${removed
              .map((component) => component.title)
              .join(', ')}. The plan above is simpler now.`,
          )
        } else {
          setNotice(
            `Switched to ${change.title}. The plan above is updated.`,
          )
        }
      }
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
    setEditingQuestionId(null)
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

  function swapComponent(component: GameComponent, buildId: string) {
    const keepBuilds = { ...selectedBuilds }
    for (const item of plan?.components ?? []) {
      keepBuilds[componentKey(item)] = item.build_id
    }
    keepBuilds[componentKey(component)] = buildId
    setSelectedBuilds(keepBuilds)
    void runPlan(answers, strategy, keepBuilds, false, {
      title: `Swap for ${buildId}`,
    })
  }

  function startNewIdea() {
    reset()
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function chooseApproach(approach: GameAlternativeApproach) {
    const keepBuilds = { ...selectedBuilds }
    for (const component of plan?.components ?? []) {
      keepBuilds[componentKey(component)] = component.build_id
    }
    const nextAnswers: Record<string, string> = {
      ...answers,
      strategy: approach.strategy,
    }
    if (
      approach.strategy === 'bigger' &&
      nextAnswers.goal !== 'target' &&
      nextAnswers.goal !== 'finish line'
    ) {
      // "Add a path and a goal" should actually ask for a path. If the
      // current goal is "side by side" or unset, use a finish line.
      nextAnswers.goal = 'finish line'
    }
    setStrategy(approach.strategy)
    setSelectedBuilds(keepBuilds)
    void runPlan(
      nextAnswers,
      approach.strategy,
      keepBuilds,
      false,
      { title: approach.title },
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
    setPlanRequestId(null)
    setAnswers({})
    setSelectedBuilds({})
    setStrategy(undefined)
    setError(null)
    setExpanded(null)
    setNotice(null)
    setHighlightId(null)
    setEditingQuestionId(null)
    setChangeSectionHighlight(false)
  }

  const titleById = new Map(
    (plan?.components ?? []).map((component) => [component.component_id, component.title]),
  )
  const editingQuestion =
    editingQuestionId === null
      ? null
      : (plan?.questions.find(
          (question) => question.question_id === editingQuestionId,
        ) ?? null)
  const shownQuestion = editingQuestion ?? plan?.next_question ?? null

  return (
    <main className="screen-width home-main">
      <section className="screen-heading">
        <div>
          <button className="back-link" type="button" onClick={onBack}>
            ← Home
          </button>
          <h1>Game Lab</h1>
        </div>
        <div className="screen-actions">
          <button
            className="button button--quiet"
            type="button"
            onClick={onOpenLibrary}
          >
            Browse build library →
          </button>
        </div>
      </section>

      <section className="game-lab-invite" aria-label="Game Lab invitation">
        <p className="lede">
          Let's explore the game you want together. I will translate your
          description into the major component parts and the build you need.
        </p>
        <p className="game-lab-cheer">
          Just describe the game in plain English and let's have fun! 🎮✨
        </p>
      </section>

      <section className="idea-panel" aria-labelledby="idea-title">
        <div>
          <p className="eyebrow">Your idea</p>
          <h2 id="idea-title">What should the game do?</h2>
          <p className="idea-panel__prompt">
            Write in your own words ✍️ The planner turns your idea into
            component jobs, sends a focused query for each job, and keeps every
            part grounded in a reviewed build. 🧱🔍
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
            disabled={searching || listening}
          >
            {searching
              ? 'Planning…'
              : plan
                ? 'Update my plan'
                : 'Plan my game'}
          </button>
          <PushToTalkButton
            onTranscript={updateIdea}
            onError={setMicError}
            onListeningChange={setListening}
            disabled={searching}
            label="Hold to describe your game"
          />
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
        {micError ? (
          <p className="assistant-mic-note" role="alert">
            {micError}
          </p>
        ) : null}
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

          {notice ? (
            <div className="plan-change" role="status">
              <span>{notice}</span>
              <button
                type="button"
                className="plan-change__dismiss"
                onClick={() => setNotice(null)}
                aria-label="Dismiss plan update"
              >
                ×
              </button>
            </div>
          ) : null}

          {plan.answers.strategy ||
          plan.questions.some((question) => question.answer) ? (
            <section
              id="plan-choices"
              className="plan-choices-summary"
              aria-labelledby="plan-choices-title"
            >
              <div className="plan-choices-summary__head">
                <h3 id="plan-choices-title">Your choices</h3>
                <span>Active choices apply to this plan.</span>
              </div>
              <dl>
                <div
                  className={`plan-choice-row plan-choice-row--approach plan-choice-row--${plan.strategy}`}
                >
                  <dt>
                    Build approach
                    <span className="plan-choice-state">Active</span>
                  </dt>
                  <dd>{strategyLabel(plan.strategy)}</dd>
                  <button
                    className="plan-choice-change"
                    type="button"
                    onClick={() => {
                      setEditingQuestionId(null)
                      scrollToSection('plan-change')
                    }}
                  >
                    Change
                  </button>
                </div>
                {plan.questions
                  .filter(
                    (question) =>
                      question.answer && question.kind !== 'strategy',
                  )
                  .map((question) => {
                    const active = questionApplies(plan, question.kind)
                    return (
                      <div
                        className={`plan-choice-row ${active ? 'is-active' : 'is-inactive'}`}
                        key={question.question_id}
                      >
                        <dt>
                          {question.prompt}
                          <span
                            className={`plan-choice-state ${active ? '' : 'is-inactive'}`}
                          >
                            {active
                              ? 'Active for this plan'
                              : 'Not used by this plan'}
                          </span>
                        </dt>
                        <dd>{question.answer}</dd>
                        <button
                          className="plan-choice-change"
                          type="button"
                          onClick={() => {
                            setEditingQuestionId(question.question_id)
                            scrollToSection('plan-question')
                          }}
                          disabled={!active}
                        >
                          Change
                        </button>
                      </div>
                    )
                  })}
              </dl>
            </section>
          ) : null}

          {shownQuestion ? (
            <section
              id="plan-question"
              className="plan-question"
              aria-labelledby="plan-question-title"
            >
              <p className="eyebrow">
                {editingQuestion
                  ? 'Change your answer'
                  : 'One question at a time'}
              </p>
              <h3 id="plan-question-title">{shownQuestion.prompt}</h3>
              <p>{shownQuestion.why}</p>
              <div className="plan-choices">
                {shownQuestion.choices.map((choice) => {
                  const selected = shownQuestion.answer === choice.value
                  return (
                    <button
                      className={`plan-choice ${selected ? 'is-selected' : ''}`}
                      key={choice.choice_id}
                      type="button"
                      onClick={() => answer(shownQuestion, choice)}
                      disabled={searching}
                      aria-pressed={selected}
                    >
                      <strong>{choice.label}</strong>
                      <span>{choice.description}</span>
                    </button>
                  )
                })}
              </div>
              {editingQuestion ? (
                <button
                  className="button button--quiet plan-question__cancel"
                  type="button"
                  onClick={() => setEditingQuestionId(null)}
                >
                  Keep current answer
                </button>
              ) : null}
            </section>
          ) : null}

          {plan.components.length > 0 ? (
            <section
              id="plan-change"
              className={`plan-alternatives ${changeSectionHighlight ? 'is-updated' : ''}`}
              aria-labelledby="alternatives-title"
            >
              {changeSectionHighlight ? (
                <span className="plan-change-section__badge">
                  Plan updated
                </span>
              ) : null}
              <div className="plan-change-heading">
                <h3 id="alternatives-title">Change the plan</h3>
                <p className="plan-note">
                  Pick another reviewed Build for a component, choose a bigger
                  approach, or start a new game idea.
                </p>
              </div>

              <div
                className={`plan-swaps ${
                  plan.strategy === 'simple'
                    ? 'plan-swaps--simple'
                    : 'plan-swaps--locked'
                }`}
              >
                <div className="plan-swaps__head">
                  <h4>Swap a component</h4>
                  <span>
                    {plan.strategy === 'simple'
                      ? 'Simple plan: you can swap a component'
                      : "Other Build Plan: you can't swap a component"}
                  </span>
                </div>
                {plan.strategy === 'simple' ? (
                  plan.components.map((component) => (
                    <div className="plan-swap" key={component.component_id}>
                      <div className="plan-swap__head">
                        <strong>{component.title}</strong>
                        <span>{component.role_label}</span>
                      </div>
                      {component.alternatives.length > 0 ? (
                        <div className="plan-swap__options">
                          {component.alternatives.map((alternative) => (
                            <button
                              className="plan-swap__option"
                              key={alternative.build_id}
                              type="button"
                              onClick={() =>
                                swapComponent(component, alternative.build_id)
                              }
                              disabled={searching}
                            >
                              {alternative.title}
                              <small>
                                {alternative.missing_parts} missing
                              </small>
                            </button>
                          ))}
                        </div>
                      ) : (
                        <p className="plan-swap__empty">
                          No other reviewed build for this job.
                        </p>
                      )}
                    </div>
                  ))
                ) : (
                  <p className="plan-swaps__locked">
                    Use “Or change the whole approach” below to rebuild this
                    plan.
                  </p>
                )}
              </div>

              <div className="plan-approach-heading">
                <h4>Or change the whole approach</h4>
              </div>
              <div className="plan-alternative-approaches">
                {plan.alternatives.map((approach) => {
                  const current = approach.strategy === plan.strategy
                  return (
                    <button
                      className={`plan-approach ${current ? 'is-current' : ''}`}
                      key={approach.approach_id}
                      type="button"
                      onClick={() => chooseApproach(approach)}
                      disabled={searching || current}
                      aria-pressed={current}
                    >
                      <strong>{approach.title}</strong>
                      {current ? (
                        <span className="plan-approach__flag">
                          Current plan
                        </span>
                      ) : null}
                      <span>{approach.summary}</span>
                      <small>{approach.when_to_use}</small>
                    </button>
                  )
                })}
              </div>

              <div className="plan-restart">
                <button
                  className="button button--quiet"
                  type="button"
                  onClick={startNewIdea}
                  disabled={searching}
                >
                  Start a new game idea
                </button>
              </div>
            </section>
          ) : null}

          <div id="plan-parts" className="plan-components">
            {plan.components.map((component) => (
              <ComponentCard
                key={component.component_id}
                component={component}
                expanded={expanded === component.component_id}
                highlighted={highlightId === component.component_id}
                highlightLabel={highlightLabel}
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

          <div id="plan-approve" className="plan-approve">
            {plan.approved ? (
              <>
                <p className="plan-approved">
                  Approved. Open a component Build Board when you are ready.
                </p>
                <div className="plan-open-buttons">
                  {plan.components.map((component) => (
                    <button
                      className="button button--primary"
                      key={component.component_id}
                      type="button"
                      onClick={() => onOpenBuild(component.build_id, 'game')}
                    >
                      Open {component.title} Build Board →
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
                  {searching ? 'Approving…' : 'Approve and Build'}
                </button>
                <p>
                  {plan.can_approve
                    ? 'Approval locks the plan. You can still start over.'
                    : 'Answer the next question before approving.'}
                </p>
              </>
            )}
          </div>

          <section className="plan-notes" aria-labelledby="plan-notes-title">
            <div>
              <h3 id="plan-notes-title">Safety</h3>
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
        </section>
      ) : null}

      {plan ? (
        <ThumbFeedback requestId={planRequestId} className="plan-feedback" />
      ) : null}

      {plan ? null : (
        <section
          className="game-lab-library"
          aria-labelledby="library-link-title"
        >
          <div>
            <p className="eyebrow">Build library</p>
            <h2 id="library-link-title">Need a different model?</h2>
            <p>
              Supplemental build boards are on their own page so the Game Lab
              stays focused on your plan.
            </p>
          </div>
          <button
            className="button button--quiet"
            type="button"
            onClick={onOpenLibrary}
          >
            Open build library →
          </button>
        </section>
      )}
    </main>
  )
}
