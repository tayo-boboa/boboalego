type AssistantPanelProps = {
  context: string
  prompts: string[]
}

export default function AssistantPanel({
  context,
  prompts,
}: AssistantPanelProps) {
  return (
    <section className="assistant-panel" aria-labelledby="assistant-title">
      <div className="assistant-panel__top">
        <div>
          <p className="eyebrow">Assistance</p>
          <h2 id="assistant-title">
            <span className="assistant-emoji" aria-hidden="true">
              🦉
            </span>{' '}
            Ask about this slide
          </h2>
        </div>
        <span className="count-pill">Reserved</span>
      </div>
      <p className="assistant-context">{context}</p>
      <div className="assistant-chips" aria-label="Suggested questions">
        {prompts.map((prompt) => (
          <button type="button" className="assistant-chip" key={prompt} disabled>
            {prompt}
          </button>
        ))}
      </div>
      <div className="assistant-input">
        <input
          className="input"
          placeholder="Ask arrives with T-022"
          disabled
          aria-label="Ask about this slide"
        />
        <button className="button button--primary" type="button" disabled>
          Send
        </button>
      </div>
      <p className="assistant-note">
        This space is reserved so the slide, build, and notebook do not jump
        when the assistant is connected.
      </p>
    </section>
  )
}
