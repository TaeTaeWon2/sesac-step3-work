import { getSessionToken } from '../../../../lib/auth'
import { NARUEN_CHAT_PATH } from '../../../../lib/chat'
import { getChatHistory, requestFastApi } from '../../../../lib/fastapi'

const noStore = { 'Cache-Control': 'no-store' }

function error(detail: string, status: number) {
  return Response.json({ detail }, { status, headers: noStore })
}

export async function GET(request: Request) {
  const token = await getSessionToken()
  if (!token) return error('로그인이 필요해요.', 401)

  const { turns, status } = await getChatHistory(token, request.signal)
  if (!turns) return error('대화 기록을 불러오지 못했어요.', status)
  return Response.json(turns, { headers: noStore })
}

export async function POST(request: Request) {
  const origin = request.headers.get('origin')
  const requestUrl = new URL(request.url)
  // Next.js can normalize the loopback hostname in request.url in development.
  const host = request.headers.get('host') ?? requestUrl.host
  if (origin && origin !== `${requestUrl.protocol}//${host}`) {
    return error('현재 온실 화면에서 다시 요청해 주세요.', 403)
  }
  const token = await getSessionToken()
  if (!token) return error('로그인이 필요해요.', 401)

  const body: unknown = await request.json().catch(() => null)
  if (!body || typeof body !== 'object' || !('message' in body) || typeof body.message !== 'string') {
    return error('보낼 메시지를 확인해 주세요.', 422)
  }
  const response = await requestFastApi(`${NARUEN_CHAT_PATH}/stream`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
    },
    body: JSON.stringify({ message: body.message }),
    signal: request.signal,
  })
  if (!response) return error('온실 API에 연결하지 못했어요.', 502)

  const contentType = response.headers.get('content-type') ?? ''
  if (response.ok && (!response.body || contentType.split(';')[0].trim() !== 'text/event-stream')) {
    return error('실시간 대화 응답을 받지 못했어요.', 502)
  }

  return new Response(response.body, {
    status: response.status,
    headers: {
      'Content-Type': contentType || 'application/json',
      'Cache-Control': 'no-store, no-transform',
      'X-Content-Type-Options': 'nosniff',
    },
  })
}
