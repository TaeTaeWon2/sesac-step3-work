import { NARUEN_ID } from './chat'
import { readJson, requestFastApi } from './fastapi'

type Schedule = {
  schedule_number: number
  idol_number: number
  title: string
  kind: string
  starts_at: string
}

type ScheduleInput = Pick<Schedule, 'title' | 'kind' | 'starts_at'>

function isNaruenSchedule(value: unknown): value is Schedule {
  if (!value || typeof value !== 'object') return false
  const schedule = value as Record<string, unknown>
  return typeof schedule.schedule_number === 'number' && schedule.idol_number === NARUEN_ID &&
    typeof schedule.title === 'string' && typeof schedule.kind === 'string' &&
    typeof schedule.starts_at === 'string'
}

export async function getNaruenSchedules(): Promise<Schedule[] | null> {
  const response = await requestFastApi(`/schedules?idol_number=${NARUEN_ID}`)
  if (!response?.ok) return null

  const data = await readJson(response)
  return Array.isArray(data) && data.every(isNaruenSchedule) ? data : null
}

export async function createNaruenSchedule(token: string, input: ScheduleInput) {
  return requestFastApi('/manager/schedules', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...input, idol_number: NARUEN_ID }),
  })
}
