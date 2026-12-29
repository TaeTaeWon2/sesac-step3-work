import type { Metadata } from 'next'
import Image from 'next/image'
import { redirect } from 'next/navigation'
import { MemberHeader } from '../components/member-header'
import { getMember, getSessionToken } from '../../lib/auth'
import { isIdolProfile, mediaUrl, NARUEN_ID } from '../../lib/chat'
import { getChatHistory, readJson, requestFastApi } from '../../lib/fastapi'
import { ChatPanel } from './chat-panel'

export const metadata: Metadata = { title: '팬 페이지 | 나루엔 온실' }

export default async function FanPage() {
  const token = await getSessionToken()
  if (!token) redirect('/')

  const [member, response, history] = await Promise.all([
    getMember(token),
    requestFastApi(`/idols/${NARUEN_ID}`),
    getChatHistory(token),
  ])
  if (!member || history.status === 401) redirect('/')

  const data = response?.ok ? await readJson(response) : null
  const profile = isIdolProfile(data) ? data : null
  const portrait = mediaUrl(profile?.image_url ?? null, 'profiles')

  return (
    <main className="fan-shell">
      <MemberHeader member={member} page="fan" />

      <div className="fan-layout">
        <section className="idol-profile" aria-labelledby="idol-name">
          {portrait ? (
            <div className="idol-portrait">
              <Image src={portrait} alt={`${profile?.name ?? '나루엔'} 프로필`} width={320} height={298} unoptimized />
            </div>
          ) : null}
          <h1 id="idol-name">{profile?.name ?? '나루엔'}</h1>
          {profile ? (
            <>
              <p>{profile.world}</p>
              <p className="idol-quote">{profile.catchphrase}</p>
            </>
          ) : <p role="status">프로필을 불러오지 못했어요.</p>}
        </section>

        <ChatPanel
          idolName={profile?.name ?? '나루엔'}
          initialTurns={history.turns ?? []}
          historyUnavailable={!history.turns}
        />
      </div>
    </main>
  )
}
