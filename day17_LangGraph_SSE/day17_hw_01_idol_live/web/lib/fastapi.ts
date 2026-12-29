import { isChatHistory, NARUEN_CHAT_PATH } from './chat'

const API_URL = (process.env.FASTAPI_BASE_URL ?? 'http://127.0.0.1:8000').replace(/\/+$/, '')

export async function requestFastApi(path: string, init: RequestInit = {}) {
  try {
    return await fetch(`${API_URL}${path}`, {
      ...init,
      cache: 'no-store',
      redirect: 'error',
      signal: init.signal ?? AbortSignal.timeout(8000),
    })
  } catch {
    return null
  }
}

export async function readJson(response: Response): Promise<unknown> {
  try {
    return await response.json()
  } catch {
    return null
  }
}

export async function getChatHistory(token: string, signal?: AbortSignal) {
  const response = await requestFastApi(NARUEN_CHAT_PATH, {
    headers: { Authorization: `Bearer ${token}` },
    signal,
  })
  if (!response?.ok) return { turns: null, status: response?.status ?? 502 }

  const data = await readJson(response)
  return isChatHistory(data) ? { turns: data, status: 200 } : { turns: null, status: 502 }
}
