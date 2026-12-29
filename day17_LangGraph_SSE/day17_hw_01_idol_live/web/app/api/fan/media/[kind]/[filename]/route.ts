import { getSessionToken } from '../../../../../../lib/auth'
import { getChatHistory, requestFastApi } from '../../../../../../lib/fastapi'

type MediaContext = { params: Promise<{ kind: string; filename: string }> }

export async function GET(request: Request, { params }: MediaContext) {
  const { kind, filename } = await params
  if ((kind !== 'profiles' && kind !== 'photos') || !/^[A-Za-z0-9_-]+\.png$/.test(filename)) {
    return new Response(null, { status: 404 })
  }

  const token = await getSessionToken()
  if (!token) return new Response(null, { status: 401 })

  const path = `/${kind}/${filename}`
  if (kind === 'photos') {
    const { turns, status } = await getChatHistory(token, request.signal)
    if (!turns) return new Response(null, { status })
    if (!turns.some((turn) => turn.photo_url === path)) return new Response(null, { status: 404 })
  }

  const response = await requestFastApi(path, { signal: request.signal })
  if (!response?.ok) return new Response(null, { status: response?.status ?? 502 })
  if (response.headers.get('content-type')?.split(';')[0] !== 'image/png') {
    return new Response(null, { status: 502 })
  }

  return new Response(response.body, {
    headers: {
      'Content-Type': 'image/png',
      'Cache-Control': 'private, no-store',
      'X-Content-Type-Options': 'nosniff',
    },
  })
}
