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

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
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

export async function exitSession(): Promise<void> {
  await request<{ status: string }>('/api/exit', { method: 'POST' })
}

export function modeLabel(mode: Mode): string {
  return mode === 'sprout' ? 'Sprout' : 'Builder'
}

export function ageLabel(ageBand: AgeBand): string {
  return ageBand === '5-7' ? 'Ages 5–7' : 'Ages 8–12'
}
