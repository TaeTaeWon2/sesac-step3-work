'use client'

import { useActionState, useState } from 'react'
import { addSchedule } from './actions'

function ScheduleFields({ pending }: { pending: boolean }) {
  const [title, setTitle] = useState('')
  const [kind, setKind] = useState('라이브 방송')
  const [date, setDate] = useState('')
  const [time, setTime] = useState('')

  return (
    <fieldset disabled={pending}>
      <div className="form-field">
        <label htmlFor="schedule-title">일정 제목</label>
        <input id="schedule-title" name="title" value={title} onChange={(event) => setTitle(event.target.value)} required />
      </div>
      <div className="form-field">
        <label htmlFor="schedule-kind">일정 종류</label>
        <input id="schedule-kind" name="kind" value={kind} onChange={(event) => setKind(event.target.value)} required />
      </div>
      <div className="schedule-start">
        <div className="form-field">
          <label htmlFor="schedule-date">시작 날짜 (한국 시간)</label>
          <input id="schedule-date" name="date" type="date" value={date} onChange={(event) => setDate(event.target.value)} required />
        </div>
        <div className="form-field">
          <label htmlFor="schedule-time">시작 시각 (한국 시간)</label>
          <input id="schedule-time" name="time" type="time" value={time} onChange={(event) => setTime(event.target.value)} required />
        </div>
      </div>
      <button className="primary-button" type="submit">{pending ? '등록하는 중…' : '일정 등록'}</button>
    </fieldset>
  )
}

export function ScheduleForm() {
  const [state, action, pending] = useActionState(addSchedule, { resetKey: 0 })

  return (
    <form className="account-form schedule-form" action={action}>
      <ScheduleFields key={state.resetKey} pending={pending} />
      {!pending && state.error ? <p className="form-error" role="alert">{state.error}</p> : null}
      {!pending && state.saved ? <p className="schedule-success" role="status">일정을 등록했어요.</p> : null}
    </form>
  )
}
