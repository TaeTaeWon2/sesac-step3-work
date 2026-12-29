import Image from 'next/image'
import Link from 'next/link'
import { redirect } from 'next/navigation'
import { getMember, getSessionToken } from '../lib/auth'
import portrait from '../public/naruen-profile.png'
import { AuthForm } from './components/auth-form'

type HomeProps = { searchParams: Promise<{ mode?: string | string[] }> }

export default async function Home({ searchParams }: HomeProps) {
  const [query, token] = await Promise.all([searchParams, getSessionToken()])
  if (token && (await getMember(token))) redirect('/fan')
  const mode = query.mode === 'signup' ? 'signup' : 'login'

  return (
    <main className="greenhouse">
      <div className="auth-shell">
        <section className="portrait-panel" aria-label="나루엔 소개">
          <div className="portrait-frame" aria-hidden="true" />
          <Image className="portrait" src={portrait} alt="자두색 단발과 이끼색 케이프를 한 나루엔" sizes="(max-width: 700px) 100vw, 560px" />
          <div className="portrait-caption">
            <span className="brand-mark" aria-hidden="true" />
            <h1>나루엔 온실</h1>
            <p>새벽 온실에서 하루의 첫 노래를 들려주는 나루엔.</p>
          </div>
        </section>

        <section className="account-panel" aria-labelledby="account-heading">
          <div className="account-content">
            <h2 id="account-heading">{mode === 'signup' ? '팬 계정 만들기' : '온실에 오신 걸 환영해요'}</h2>
            <nav className="account-nav" aria-label="계정 메뉴">
              <Link href="/" aria-current={mode === 'login' ? 'page' : undefined}>로그인</Link>
              <Link href="/?mode=signup" aria-current={mode === 'signup' ? 'page' : undefined}>회원 가입</Link>
            </nav>
            <AuthForm key={mode} mode={mode} />
          </div>
        </section>
      </div>
    </main>
  )
}
