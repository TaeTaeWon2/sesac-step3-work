import Link from 'next/link'
import type { Member } from '../../lib/auth'
import { signOut } from '../actions'

export function MemberHeader({ member, page }: { member: Member; page: 'fan' | 'manager' }) {
  return (
    <header className="fan-header">
      <Link className="fan-brand" href="/fan">
        <span className="brand-mark" aria-hidden="true" />
        나루엔 온실
      </Link>
      {member.role === 'manager' ? (
        <nav className="member-nav" aria-label="온실 메뉴">
          <Link href="/fan" aria-current={page === 'fan' ? 'page' : undefined}>대화</Link>
          <Link href="/manager" aria-current={page === 'manager' ? 'page' : undefined}>매니저</Link>
        </nav>
      ) : null}
      <div className="fan-account">
        <span>{member.nickname}</span>
        <form action={signOut}><button className="quiet-button" type="submit">로그아웃</button></form>
      </div>
    </header>
  )
}
