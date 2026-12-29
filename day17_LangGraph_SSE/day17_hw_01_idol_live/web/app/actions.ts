'use server'

import { redirect } from 'next/navigation'
import { clearSession, readAuthJson, requestAuth, saveSession } from '../lib/auth'

export type FormState = { error?: string; username?: string; nickname?: string; joined?: boolean }

function readField(form: FormData, key: string) {
  const field = form.get(key)
  return typeof field === 'string' ? field : ''
}

const offline = '나루엔 온실 서버에 연결하지 못했어요. API 서버가 켜져 있는지 확인해 주세요.'

export async function signIn(_state: FormState, form: FormData): Promise<FormState> {
  const username = readField(form, 'username').trim()
  const password = readField(form, 'password')
  if (!username || !password.trim()) return { username, error: '아이디와 비밀번호를 입력해 주세요.' }

  const response = await requestAuth('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password }),
  })
  if (!response) return { username, error: offline }
  if (response.status === 401) return { username, error: '아이디 또는 비밀번호가 올바르지 않아요.' }
  if (!response.ok) return { username, error: '로그인을 완료하지 못했어요. 다시 확인해 주세요.' }

  const body = await readAuthJson(response)
  if (typeof body?.access_token !== 'string' || !body.access_token || body.token_type !== 'bearer') {
    return { username, error: '로그인 응답을 확인하지 못했어요. 다시 시도해 주세요.' }
  }

  await saveSession(body.access_token)
  redirect('/fan')
}

export async function signUp(_state: FormState, form: FormData): Promise<FormState> {
  const username = readField(form, 'username').trim()
  const nickname = readField(form, 'nickname').trim()
  const password = readField(form, 'password')
  const fields = { username, nickname }
  if (!username || !nickname || !password.trim()) {
    return { ...fields, error: '닉네임, 아이디, 비밀번호를 모두 입력해 주세요.' }
  }

  const response = await requestAuth('/auth/signup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, nickname, password }),
  })
  if (!response) return { ...fields, error: offline }
  if (response.status === 409) return { ...fields, error: '이미 사용 중인 아이디예요.' }
  if (response.status !== 201) return { ...fields, error: '가입을 완료하지 못했어요. 입력을 다시 확인해 주세요.' }
  return { joined: true }
}

export async function signOut() {
  await clearSession()
  redirect('/')
}
