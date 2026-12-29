export const NARUEN_ID = 4
export const NARUEN_CHAT_PATH = `/chat/${NARUEN_ID}/messages`

export type ChatTurn = {
  message: string
  reply: string
  photo_url: string | null
}

export type IdolProfile = {
  name: string
  world: string
  catchphrase: string
  image_url: string
}

export function isChatHistory(value: unknown): value is ChatTurn[] {
  return Array.isArray(value) && value.every((item) => {
    if (!item || typeof item !== 'object') return false
    return typeof item.message === 'string' && typeof item.reply === 'string' &&
      (typeof item.photo_url === 'string' || item.photo_url === null)
  })
}

export function isIdolProfile(value: unknown): value is IdolProfile {
  if (!value || typeof value !== 'object') return false
  const profile = value as Record<string, unknown>
  return ['name', 'world', 'catchphrase', 'image_url'].every((key) => typeof profile[key] === 'string')
}

export function mediaUrl(path: string | null, kind: 'profiles' | 'photos') {
  const match = path?.match(/^\/(profiles|photos)\/[A-Za-z0-9_-]+\.png$/)
  return match?.[1] === kind ? `/api/fan/media${path}` : null
}
