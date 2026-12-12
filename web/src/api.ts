export type Mode = 'sprout' | 'builder'
export type AgeBand = '5-7' | '8-12'
export type AccountKind = 'pending' | 'member' | 'visitor'

export type Avatar = {
  id: string
  nickname: string
  avatar: string
  age_band: AgeBand
  mode: Mode
}

export type Team = {
  id: string
  name: string
}

export type Permissions = {
  session_boards: boolean
  games: boolean
  builds: boolean
  avatars: boolean
  projects: boolean
  profile: boolean
}

export type Session = {
  account: AccountKind
  team: Team
  member: Avatar | null
  mode: Mode
  age_band: AgeBand | null
  permissions: Permissions
  avatars?: Avatar[]
}

type ErrorBody = {
  error?: {
    code?: string
    message?: string
  }
}

export class ApiRequestError extends Error {
  status: number
  code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.name = 'ApiRequestError'
    this.status = status
    this.code = code
  }
}

async function request<T>(
  path: string,
  init?: RequestInit,
  timeoutMs = 15000,
): Promise<T> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), timeoutMs)
  try {
    const response = await fetch(path, {
      ...init,
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
      signal: init?.signal ?? controller.signal,
    })
    const body = (await response.json().catch(() => null)) as
      | T
      | ErrorBody
      | null
    if (!response.ok) {
      const error = (body as ErrorBody | null)?.error
      throw new ApiRequestError(
        response.status,
        error?.code ?? 'UNKNOWN',
        error?.message ?? 'Something went wrong. Ask your coach.',
      )
    }
    return body as T
  } catch (caught) {
    if (
      caught instanceof DOMException &&
      caught.name === 'AbortError'
    ) {
      throw new ApiRequestError(
        0,
        'TIMEOUT',
        'That took too long. Ask your coach or try again.',
      )
    }
    throw caught
  } finally {
    window.clearTimeout(timer)
  }
}

export async function enterTeam(
  teamCode: string,
  visitor = false,
  mode: Mode = 'builder',
): Promise<Session> {
  return request<Session>('/api/enter', {
    method: 'POST',
    body: JSON.stringify({
      team_code: teamCode,
      visitor,
      ...(visitor ? { mode } : {}),
    }),
  })
}

export async function selectMember(memberId: string): Promise<Session> {
  return request<Session>('/api/select-member', {
    method: 'POST',
    body: JSON.stringify({ member_id: memberId }),
  })
}

export async function startVisitor(
  mode: Mode = 'builder',
): Promise<Session> {
  return request<Session>('/api/visitor', {
    method: 'POST',
    body: JSON.stringify({ mode }),
  })
}

export async function enterVisitorFromPending(
  mode: Mode = 'builder',
): Promise<Session> {
  return request<Session>('/api/enter/visitor', {
    method: 'POST',
    body: JSON.stringify({ mode }),
  })
}

export async function getSession(): Promise<Session> {
  return request<Session>('/api/session')
}

export async function coachLogin(pin: string): Promise<void> {
  await request<{ account: string }>('/api/coach/login', {
    method: 'POST',
    body: JSON.stringify({ pin }),
  })
}

export type AdminProjectStatus = 'pending' | 'approved' | 'rejected'

export type AdminProject = {
  id: string
  title: string
  session: number | null
  description: string
  status: AdminProjectStatus | 'deleted'
  video_url: string | null
}

export async function getAdminProjects(
  status: AdminProjectStatus | 'all',
): Promise<{ projects: AdminProject[]; count: number }> {
  const query = new URLSearchParams({ status })
  return request<{ projects: AdminProject[]; count: number }>(
    `/api/coach/projects?${query}`,
  )
}

export async function approveProject(id: string): Promise<AdminProject> {
  return request<AdminProject>(
    `/api/projects/${encodeURIComponent(id)}/approve`,
    { method: 'POST' },
  )
}

export async function rejectProject(id: string): Promise<AdminProject> {
  return request<AdminProject>(
    `/api/projects/${encodeURIComponent(id)}/reject`,
    { method: 'POST' },
  )
}

export async function unpublishProject(id: string): Promise<AdminProject> {
  return request<AdminProject>(
    `/api/coach/projects/${encodeURIComponent(id)}/unpublish`,
    { method: 'POST' },
  )
}

export async function deleteProject(id: string): Promise<void> {
  await request<{ status: string }>(
    `/api/projects/${encodeURIComponent(id)}`,
    { method: 'DELETE' },
  )
}

export type SourceRow = {
  chunk_id: string
  doc_id: string | null
  session: string | null
  visibility: string | null
  approved: boolean
  snippet: string | null
}

export async function getSources(
  status: 'pending' | 'approved' | 'all',
  limit = 50,
): Promise<{
  sources: SourceRow[]
  counts: { pending: number; approved: number }
}> {
  const query = new URLSearchParams({ status, limit: String(limit) })
  return request<{
    sources: SourceRow[]
    counts: { pending: number; approved: number }
  }>(`/api/coach/sources?${query}`)
}

export async function setSourcesApproved(
  chunkIds: string[],
  approved: boolean,
): Promise<{ updated: number; approved: boolean }> {
  return request<{ updated: number; approved: boolean }>(
    '/api/coach/sources/approval',
    {
      method: 'POST',
      body: JSON.stringify({ chunk_ids: chunkIds, approved }),
    },
  )
}

export type SafetyEvent = {
  event_id: string
  created_at_ms: number
  severity: 'info' | 'warn' | 'urgent'
  category: string
  harness_id: string | null
  route: string | null
  run_id: string | null
  acknowledged_at_ms: number | null
  acknowledged_by: string | null
}

export type SafetyEvents = {
  events: SafetyEvent[]
  counts: {
    total: number
    unacknowledged: number
    urgent_unacknowledged: number
  }
}

export async function getSafetyEvents(params?: {
  severity?: 'info' | 'warn' | 'urgent'
  acknowledged?: boolean
  limit?: number
}): Promise<SafetyEvents> {
  const query = new URLSearchParams()
  if (params?.severity) query.set('severity', params.severity)
  if (params?.acknowledged !== undefined) {
    query.set('acknowledged', String(params.acknowledged))
  }
  if (params?.limit) query.set('limit', String(params.limit))
  return request<SafetyEvents>(`/api/coach/safety/events?${query}`)
}

export async function acknowledgeSafetyEvent(id: string): Promise<void> {
  await request<{ event_id: string; acknowledged: boolean }>(
    `/api/coach/safety/events/${encodeURIComponent(id)}/ack`,
    { method: 'POST' },
  )
}

export async function acknowledgeUrgentSafety(): Promise<number> {
  const body = await request<{ acknowledged: number }>(
    '/api/coach/safety/ack-urgent',
    { method: 'POST' },
  )
  return body.acknowledged
}

export async function getCoachSession(): Promise<boolean> {
  try {
    await request<{ account: string }>('/api/coach/session', undefined, 5000)
    return true
  } catch (error) {
    if (error instanceof ApiRequestError && error.status === 403) {
      return false
    }
    throw error
  }
}

export async function coachLogout(): Promise<void> {
  await request<{ status: string }>('/api/coach/logout', { method: 'POST' })
}

export type PulseWarning = {
  code: string
  severity: 'info' | 'warn' | 'urgent'
  message: string
}

export type Pulse = {
  schema_version: number
  generated_at: string
  app: { version: string; python: string; platform: string }
  capture: CaptureHealth & {
    last_write_ms: number | null
    last_write_age_seconds: number | null
    deltas: Record<string, number | null>
  }
  storage: {
    data_dir: string
    disk_free_bytes: number | null
    disk_total_bytes: number | null
    trace_db_bytes: number | null
    trace_wal_bytes: number | null
    safety_db_bytes: number | null
    datasets_bytes: number | null
    reports_bytes: number | null
  }
  safety: {
    counts: {
      total: number
      unacknowledged: number
      urgent_unacknowledged: number
    }
    last_24h: { info: number; warn: number; urgent: number }
  }
  evaluation: {
    path: string
    generated_at: string | null
    passed: boolean | null
    failures: string[]
    pending: string[]
  } | null
  ingest: Record<string, unknown> | null
  warnings: PulseWarning[]
}

export async function getPulse(): Promise<Pulse> {
  return request<Pulse>('/api/coach/pulse')
}

export type CoachNetwork = {
  origin: string
  host: string
  scheme: string
  port: number
  lan_urls: string[]
}

export async function getCoachNetwork(): Promise<CoachNetwork> {
  return request<CoachNetwork>('/api/coach/network', undefined, 5000)
}

export type CoachCredentials = {
  coach_pin_source: 'env' | 'coach'
  team_code_source: 'env' | 'coach'
  uses_default_pin: boolean
  token_ttl_seconds: number
}

export type CoachCredentialUpdate = {
  current_pin: string
  team_code?: string
  coach_pin?: string
}

export async function getCoachCredentials(): Promise<CoachCredentials> {
  return request<CoachCredentials>('/api/coach/credentials')
}

export async function saveCoachCredentials(
  update: CoachCredentialUpdate,
): Promise<CoachCredentials & { changed: Record<string, boolean> }> {
  return request<CoachCredentials & { changed: Record<string, boolean> }>(
    '/api/coach/credentials',
    { method: 'PUT', body: JSON.stringify(update) },
  )
}

export type CaptureHealth = {
  enabled: boolean
  healthy: boolean
  content_mode: 'none' | 'redacted'
  queued: number
  written: number
  dropped: number
  write_errors: number
  redaction_errors: number
  last_error_class: string | null
  registry_ok: boolean
  content_ok: boolean
}

export type AssistanceTraceState = {
  enabled: boolean
  enabled_source: 'env' | 'coach'
  content_mode: 'none' | 'redacted'
  content_source: 'env' | 'coach'
  env: { enabled: boolean; content_mode: 'none' | 'redacted' }
  settings_ok: boolean
  capture: CaptureHealth
  retention_days: number
}

export async function getAssistanceTrace(): Promise<AssistanceTraceState> {
  return request<AssistanceTraceState>('/api/coach/assistance-trace')
}

export async function saveAssistanceTrace(
  update: Partial<Pick<AssistanceTraceState, 'enabled' | 'content_mode'>>,
): Promise<AssistanceTraceState> {
  return request<AssistanceTraceState>('/api/coach/assistance-trace', {
    method: 'PUT',
    body: JSON.stringify(update),
  })
}

export async function resetAssistanceTrace(): Promise<AssistanceTraceState> {
  return request<AssistanceTraceState>('/api/coach/assistance-trace', {
    method: 'DELETE',
  })
}


export type FeedbackValue = 'up' | 'down'

export async function saveFeedback(
  requestId: string,
  value: FeedbackValue,
  note?: string,
): Promise<{ note: string | null }> {
  return request<{
    request_id: string
    value: FeedbackValue
    note: string | null
    source: string
  }>(
    `/api/assistance/feedback/${encodeURIComponent(requestId)}`,
    {
      method: 'PUT',
      body: JSON.stringify({
        value,
        ...(note === undefined ? {} : { note }),
      }),
    },
    8000,
  )
}

export async function clearFeedback(requestId: string): Promise<void> {
  await request<{ request_id: string; value: null; source: string }>(
    `/api/assistance/feedback/${encodeURIComponent(requestId)}`,
    { method: 'DELETE' },
    8000,
  )
}


export type CoachTraceFilters = {
  harness?: string
  phase?: string
  status?: string
  thumbs?: string
  review?: string
  from_ms?: number
  before_ms?: number
}

export type CoachRun = {
  run_id: string
  created_at_ms: number
  harness_id: string
  harness_phase: string
  harness_version: string
  status: string
  generation_mode: string
  content_mode: string
  latency_ms: number
  fallback_reason: string | null
  review_state: string | null
  confidence: number | null
  safety_category: string | null
  plan_id: string | null
  plan_version: number | null
  thumb: 'up' | 'down' | null
  severity?: number
}

export type CoachSummary = {
  runs: number
  errors: number
  fallbacks: number
  thumbs_up: number
  thumbs_down: number
  latency_ms: { p50: number | null; p95: number | null; p99: number | null }
}

export type CoachTraceList = {
  runs: CoachRun[]
  next_cursor: string | null
  summary: CoachSummary
  queue_depth: number
  weekly_cap: { limit: number; reviewed: number; remaining: number }
}

export type CoachReview = {
  reviewer_kind: 'coach' | 'judge'
  rubric_version: number
  accuracy: number | null
  relevancy: number | null
  reason: string | null
  note: string | null
  judge_model: string | null
  updated_at_ms: number
}

export type CoachTraceDetail = CoachRun & {
  code_revision: string
  content_version: string
  app_version: string
  intent: string | null
  audience: string | null
  age_mode: string | null
  hint_level: number | null
  modality: string | null
  provider: string | null
  model: string | null
  fallback_used: number | null
  error_class: string | null
  deterministic_ms: number | null
  model_ms: number | null
  input_length: number
  output_length: number
  citations: string[] | null
  evidence: Record<string, unknown> | null
  attempts: Record<string, unknown>[] | null
  content: {
    input: string | null
    output: string | null
    redactions: Record<string, number> | null
  } | null
  feedback: {
    source: string
    value: string
    note: string | null
    created_at_ms: number
  }[]
  reviews: CoachReview[]
}

export async function getCoachTraces(params: {
  view: 'queue' | 'all'
  filters?: CoachTraceFilters
  cursor?: string | null
}): Promise<CoachTraceList> {
  const query = new URLSearchParams({ view: params.view })
  for (const [key, value] of Object.entries(params.filters ?? {})) {
    if (value !== undefined && value !== null && value !== '') {
      query.set(key, String(value))
    }
  }
  if (params.cursor) {
    query.set('cursor', params.cursor)
  }
  return request<CoachTraceList>(`/api/coach/traces?${query}`)
}

export async function getCoachTrace(
  requestId: string,
): Promise<CoachTraceDetail> {
  return request<CoachTraceDetail>(
    `/api/coach/traces/${encodeURIComponent(requestId)}`,
  )
}

export async function saveCoachReview(
  requestId: string,
  body: {
    action: 'save' | 'skip'
    accuracy: number | null
    relevancy: number | null
    reason: string | null
    note: string | null
  },
): Promise<{ run_id: string; review_state: string }> {
  return request<{ run_id: string; review_state: string }>(
    `/api/coach/traces/${encodeURIComponent(requestId)}/review`,
    { method: 'PUT', body: JSON.stringify(body) },
  )
}

export async function deleteCoachTrace(
  requestId: string,
): Promise<{ deleted: { runs: number; feedback: number; reviews: number } }> {
  return request<{
    deleted: { runs: number; feedback: number; reviews: number }
  }>(`/api/coach/traces/${encodeURIComponent(requestId)}`, {
    method: 'DELETE',
  })
}

export async function deleteCoachTraces(body: {
  scope: 'filter' | 'all'
  filters?: CoachTraceFilters
  confirm?: string
}): Promise<{ deleted: { runs: number; feedback: number; reviews: number } }> {
  return request<{
    deleted: { runs: number; feedback: number; reviews: number }
  }>('/api/coach/traces/delete', {
    method: 'POST',
    body: JSON.stringify(body),
  })
}

export async function exitSession(): Promise<void> {
  await request<{ status: string }>('/api/exit', { method: 'POST' })
}

export function modeLabel(mode: Mode): string {
  return mode === 'sprout' ? 'Sprout' : 'Builder'
}

export function ageLabel(ageBand: AgeBand): string {
  return ageBand === '5-7' ? 'Ages 5–7' : 'Ages 8–12'
}

export type Slide = {
  number: number
  kind: string
  title: string
  bullets: string[]
  notes: string
  images: { url: string; alt: string }[]
  image_url?: string | null
  notebook_pages: number[]
  notepad: boolean
  activity_id: string | null
  build_relevant?: boolean
}

export type BuildRef = {
  build_id: string
  title: string
  role: 'guided' | 'reused' | 'related' | 'supplement' | 'book2'
  kind: 'guide' | 'book2'
  group: string | null
  page_start?: number
  page_end?: number
  page_count?: number
}

export type SessionSummary = {
  number: number
  session_id: string
  title: string
  outcomes: string[]
  slide_count: number
  builds: BuildRef[]
  supplement_count: number
}

export type SessionDetail = SessionSummary & {
  slides: Slide[]
  activities: {
    unit_id: string
    title: string
    tasks: string[]
    outcomes: string[]
    review_state: string
    slide: number | null
  }[]
  supplemental_builds: BuildRef[]
  notebook_pages: number[]
}

export type BuildPage = {
  page: number
  title: string
  kind?: string
  image_url: string | null
  fallback_url?: string | null
  illustration_url?: string | null
}

export type BuildPart = {
  part_id: string
  name: string
  color: string | null
  quantity: number
  pages: number[]
  confidence_band: string
  image_url?: string | null
}

export type BuildDetail = {
  build_id: string
  title: string
  source: string
  illustration_url?: string | null
  pages: BuildPage[]
  steps?: { step_id: string; step_number: number; pages: number[] }[]
  parts: BuildPart[]
  parts_note: string | null
}

export type NotebookPage = {
  page: number
  title: string
  text: string
  image_url: string
}

export async function getSessions(): Promise<SessionSummary[]> {
  const body = await request<{ sessions: SessionSummary[] }>('/api/sessions')
  return body.sessions
}

export async function getSessionDetail(number: number): Promise<SessionDetail> {
  return request<SessionDetail>(`/api/sessions/${number}`)
}

export async function getBuilds(): Promise<BuildRef[]> {
  const body = await request<{ builds: BuildRef[] }>('/api/builds')
  return body.builds
}

export async function getBuild(buildId: string): Promise<BuildDetail> {
  return request<BuildDetail>(`/api/builds/${encodeURIComponent(buildId)}`)
}

export async function getNotebookPage(page: number): Promise<NotebookPage> {
  return request<NotebookPage>(`/api/notebook/${page}`)
}

export type CurriculumBrief = {
  session: number
  session_title: string
  slide: number
  slide_title: string
  role: string
  role_label: string
  goal: string
  expected: string[]
  notebook_pages: number[]
  build_title: string | null
  vocabulary: { term: string; definition: string }[]
  hint_count: number
}

export type CurriculumAssistance = {
  request_id?: string | null
  brief: CurriculumBrief
  suggestions: string[]
  starter: string
}

export type CurriculumReply = {
  request_id?: string | null
  reply: string
  suggestions: string[]
  hint_level: number
  intent: string
  role: string
  role_label: string
  audience: 'student' | 'facilitator'
  provider: string
  citations: string[]
  safety: string | null
}

export type ChatTurn = {
  role: 'user' | 'assistant'
  text: string
}

export type BuildBrief = {
  build_id: string
  build_title: string
  page: number
  page_count: number
  page_title: string
  page_kind: string
  role_label: string
  step_number: number | null
  goal: string
  expected: string[]
  pieces: { label: string; quantity: string | null }[]
  safety: string[]
  hint_count: number
  has_description: boolean
}

export type BuildAssistance = {
  request_id?: string | null
  brief: BuildBrief
  suggestions: string[]
  starter: string
}

export type BuildReply = {
  request_id?: string | null
  reply: string
  suggestions: string[]
  hint_level: number
  intent: string
  role: string
  role_label: string
  audience: 'student' | 'facilitator'
  provider: string
  citations: string[]
  safety: string | null
}

export async function getBuildAssistance(
  buildId: string,
  page: number,
  audience: 'student' | 'facilitator',
  ageMode: Mode,
): Promise<BuildAssistance> {
  const query = new URLSearchParams({ audience, age_mode: ageMode })
  return request<BuildAssistance>(
    `/api/builds/${encodeURIComponent(buildId)}/pages/${page}/assistance?${query}`,
  )
}

export async function askBuild(payload: {
  build_id: string
  page: number
  message: string
  audience: 'student' | 'facilitator'
  age_mode: Mode
  hint_level: number
  history: ChatTurn[]
}): Promise<BuildReply> {
  return request<BuildReply>('/api/assistance/build', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function getSlideAssistance(
  session: number,
  slide: number,
  audience: 'student' | 'facilitator',
  ageMode: Mode,
): Promise<CurriculumAssistance> {
  const query = new URLSearchParams({ audience, age_mode: ageMode })
  return request<CurriculumAssistance>(
    `/api/sessions/${session}/slides/${slide}/assistance?${query}`,
  )
}

export async function askCurriculum(payload: {
  session: number
  slide: number
  message: string
  audience: 'student' | 'facilitator'
  age_mode: Mode
  hint_level: number
  history: ChatTurn[]
}): Promise<CurriculumReply> {
  return request<CurriculumReply>(
    '/api/assistance/curriculum',
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
    10000,
  )
}

export type AskReply = {
  request_id?: string | null
  reply: string
  full_reply: string
  status: 'answered' | 'candidates' | 'refused'
  suggestions: string[]
  safety: string | null
  intent: string | null
}

export async function askQuestion(payload: {
  message: string
  age_mode: Mode
  session_number?: number | null
}): Promise<AskReply> {
  return request<AskReply>('/api/voice/ask', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export type GameCandidate = {
  candidate_id: string
  build_id: string
  title: string
  pages: number[]
  matched_capabilities: string[]
  matched_families: string[]
  steps: number
  parts: { part_id: string; name: string; quantity: number; color: string | null }[]
}

export async function describeGameIdea(
  text: string,
): Promise<GameCandidate[]> {
  const body = await request<{ candidates: GameCandidate[] }>(
    '/api/game-lab/describe',
    {
      method: 'POST',
      body: JSON.stringify({ text }),
    },
  )
  return body.candidates
}

export type GameStrategy = 'core' | 'split' | 'simple' | 'bigger'
export type GameReviewState =
  | 'grounded'
  | 'needs_coach_review'
  | 'needs_clarification'
  | 'approved'
export type GamePartState = 'ready' | 'check' | 'missing' | 'household'

export type GameRetrievalQuery = {
  query_id: string
  role: string
  capability: string
  text: string
  why: string
  expected_builds: string[]
}

export type GameIntent = {
  idea: string
  normalised: string
  capabilities: string[]
  families: string[]
  roles: string[]
  optional_roles: string[]
  queries: GameRetrievalQuery[]
  explicit_builds: string[]
  load: string | null
  transport: boolean
  passenger: boolean
  notes: string[]
}

export type GamePart = {
  part_id: string | null
  name: string
  quantity: number
  color: string | null
  state: GamePartState
  chosen_label: string
  household_id: string | null
  household_label: string | null
  alternatives: string[]
  image_url: string | null
  image_source: string | null
}

export type GameStep = {
  step_id: string
  order: number
  instruction: string
  verification: string
  pages: number[]
  source: 'build' | 'integration'
  review_state: 'grounded' | 'needs_coach_review'
  image_url: string | null
}

export type GameHouseholdConversion = {
  household_id: string
  label: string
  for_part: string
  needed: boolean
  steps: string[]
  tools: string[]
  age_floor: string
  hazards: string[]
  limits: string[]
  cleanup: string[]
  review_state: 'authored' | 'needs_review'
}

export type GameBuildAlternative = {
  build_id: string
  title: string
  pages: number[]
  score: number
  missing_parts: number
  why: string
}

export type GameComponent = {
  component_id: string
  role: string
  role_label: string
  capabilities: string[]
  build_id: string
  title: string
  pages: number[]
  score: number
  why: string
  steps: GameStep[]
  parts: GamePart[]
  household: GameHouseholdConversion[]
  safety: string[]
  tools: string[]
  alternatives: GameBuildAlternative[]
  review_state: 'grounded' | 'needs_coach_review'
}

export type GameIntegrationStep = {
  step_id: string
  instruction: string
  verification: string
  connects: string[]
  why: string
  review_state: 'needs_coach_review'
}

export type GamePlanChoice = {
  choice_id: string
  label: string
  value: string
  description: string
}

export type GamePlanQuestion = {
  question_id: string
  kind: string
  prompt: string
  choices: GamePlanChoice[]
  why: string
  answer: string | null
}

export type GameAlternativeApproach = {
  approach_id: string
  title: string
  summary: string
  strategy: GameStrategy
  when_to_use: string
}

export type GameBuildPlan = {
  schema_version: string
  plan_id: string
  plan_version: number
  idea: string
  title: string
  summary: string
  goal: string
  age_band: Mode
  strategy: GameStrategy
  intent: GameIntent
  components: GameComponent[]
  integration_steps: GameIntegrationStep[]
  questions: GamePlanQuestion[]
  next_question: GamePlanQuestion | null
  alternatives: GameAlternativeApproach[]
  household: GameHouseholdConversion[]
  safety: string[]
  caveats: string[]
  reasoning: string[]
  answers: Record<string, string>
  review_state: GameReviewState
  can_approve: boolean
  approved: boolean
  citations: string[]
}

export type GamePlanResponse = {
  request_id?: string | null
  plan: GameBuildPlan
  reply: string
  next_question: GamePlanQuestion | null
}

export async function planGame(payload: {
  text: string
  answers?: Record<string, string>
  strategy?: GameStrategy
  selected_builds?: Record<string, string>
  include_household?: boolean
  approved?: boolean
}): Promise<GamePlanResponse> {
  return request<GamePlanResponse>('/api/game-lab/plan', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}
