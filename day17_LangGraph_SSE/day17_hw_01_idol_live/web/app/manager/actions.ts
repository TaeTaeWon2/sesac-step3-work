'use server'

import { revalidatePath } from 'next/cache'
import { redirect } from 'next/navigation'
import { requireManagerSession } from '../../lib/auth'
import { createNaruenSchedule } from '../../lib/schedules'

export type ScheduleFormState = {
  resetKey: number
  error?: string
  saved?: boolean
}

function readText(form: FormData, name: string) {
  const field = form.get(name)
  return typeof field === 'string' ? field.trim() : ''
}

export async function addSchedule(previous: ScheduleFormState, form: FormData): Promise<ScheduleFormState> {
  const { token } = await requireManagerSession()
  const resetKey = previous.resetKey
  const title = readText(form, 'title')
  const kind = readText(form, 'kind')
  const date = readText(form, 'date')
  const time = readText(form, 'time')

  if (!title || !kind) return { resetKey, error: '일정 제목과 종류를 입력해 주세요.' }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !/^\d{2}:\d{2}$/.test(time)) {
    return { resetKey, error: '시작 날짜와 시각을 한국 시간으로 입력해 주세요.' }
  }

  const response = await createNaruenSchedule(token, { title, kind, starts_at: `${date}T${time}` })
  if (response?.status === 401) redirect('/')
  if (response?.status === 403) redirect('/fan')
  if (response?.status === 404) return { resetKey, error: '나루엔을 찾을 수 없어요.' }
  if (response?.status === 409) return { resetKey, error: '같은 시작 시각에 나루엔의 일정이 이미 있어요.' }
  if (response?.status === 422) return { resetKey, error: '일정 제목, 종류, 시작 날짜와 시각을 확인해 주세요.' }
  if (response?.status !== 201) {
    return { resetKey, error: '등록 결과를 확인하지 못했어요. 다시 등록하기 전에 일정 목록을 확인해 주세요.' }
  }

  revalidatePath('/manager')
  return { resetKey: resetKey + 1, saved: true }
}
