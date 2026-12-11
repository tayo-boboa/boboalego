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
              🧱
            </span>{' '}
            Build helper is next
          </h2>
        </div>
        <span className="count-pill">Next</span>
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
          placeholder="Build helper arrives next"
          disabled
          aria-label="Ask about this build page"
        />
        <button className="button button--primary" type="button" disabled>
          Send
        </button>
      </div>
      <p className="assistant-note">
        The slide helper is live on session boards. Build-page assistance is the
        next piece, so keep using the parts drawer and page reader here.
      </p>
    </section>
  )
}
