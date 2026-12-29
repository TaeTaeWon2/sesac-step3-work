import type { Metadata } from 'next'
import { MemberHeader } from '../components/member-header'
import { requireManagerSession } from '../../lib/auth'
import { getNaruenSchedules } from '../../lib/schedules'
import { ScheduleForm } from './schedule-form'

export const metadata: Metadata = { title: '일정 관리 | 나루엔 온실' }

export default async function ManagerPage() {
  const { member } = await requireManagerSession()
  const schedules = await getNaruenSchedules()

  return (
    <main className="fan-shell">
      <MemberHeader member={member} page="manager" />
      <h1 className="manager-title">나루엔 일정 관리</h1>
      <div className="manager-layout">
        <section className="manager-card" aria-labelledby="schedule-form-heading">
          <h2 id="schedule-form-heading">일정 등록</h2>
          <ScheduleForm />
        </section>

        <section className="manager-card" aria-labelledby="schedule-list-heading">
          <h2 id="schedule-list-heading">일정 목록</h2>
          {schedules === null ? (
            <p className="form-error" role="alert">일정 목록을 불러오지 못했어요. 페이지를 새로고침해 주세요.</p>
          ) : schedules.length ? (
            <div className="schedule-table-wrap">
              <table className="schedule-table">
                <thead><tr><th scope="col">제목</th><th scope="col">종류</th><th scope="col">시작 시각 (한국 시간)</th></tr></thead>
                <tbody>
                  {schedules.map((schedule) => (
                    <tr key={schedule.schedule_number}>
                      <th scope="row">{schedule.title}</th>
                      <td>{schedule.kind}</td>
                      <td><time dateTime={`${schedule.starts_at}+09:00`}>{schedule.starts_at.replace('T', ' ')}</time></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : <p className="schedule-empty">등록된 일정이 없어요.</p>}
        </section>
      </div>
    </main>
  )
}
