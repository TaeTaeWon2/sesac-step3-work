import { cookies } from 'next/headers'
import { redirect } from 'next/navigation'
import { readJson, requestFastApi } from './fastapi'

const SESSION_COOKIE = 'naruen_session'
const SESSION_TTL_SECONDS = 60 * 60 // FastAPI의 SESSION_TTL_SECONDS와 같은 값입니다.

type AuthEndpoint = '/auth/signup' | '/auth/login' | '/auth/me'

export type Member = {
  nickname: string
  role: 'fan' | 'manager'
}

export async function requestAuth(path: AuthEndpoint, init: RequestInit = {}) {
  return requestFastApi(path, init)
}

export async function readAuthJson(response: Response): Promise<Record<string, unknown> | null> {
  const body = await readJson(response)
  return body && typeof body === 'object' && !Array.isArray(body)
    ? (body as Record<string, unknown>)
    : null
}

export async function getSessionToken() {
  return (await cookies()).get(SESSION_COOKIE)?.value
}

export async function getMember(token: string): Promise<Member | null> {
  const response = await requestAuth('/auth/me', { headers: { Authorization: `Bearer ${token}` } })
  if (!response?.ok) return null

  const body = await readAuthJson(response)
  if (!body || typeof body.nickname !== 'string' || (body.role !== 'fan' && body.role !== 'manager')) {
    return null
  }
  return { nickname: body.nickname, role: body.role }
}

export async function requireManagerSession() {
  const token = await getSessionToken()
  if (!token) redirect('/')

  const member = await getMember(token)
  if (!member) redirect('/')
  if (member.role !== 'manager') redirect('/fan')

  return { token, member }
}

export async function saveSession(token: string) {
  const store = await cookies()
  store.set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: process.env.NODE_ENV === 'production',
    sameSite: 'lax',
    path: '/',
    maxAge: SESSION_TTL_SECONDS,
  })
}

export async function clearSession() {
  const store = await cookies()
  store.delete(SESSION_COOKIE)
}
