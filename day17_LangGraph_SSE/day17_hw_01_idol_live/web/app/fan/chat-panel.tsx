'use client'

import Image from 'next/image'
import Link from 'next/link'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { isChatHistory, mediaUrl, type ChatTurn } from '../../lib/chat'
import { readChatEvents } from '../../lib/sse'

type Draft = ChatTurn & { notice: string }

const CHAT_URL = '/api/fan/chat'

function responseError(status: number) {
  if (status === 401) return '로그인이 만료됐어요. 다시 로그인해 주세요.'
  if (status === 404) return '나루엔을 찾을 수 없어요.'
  if (status === 422) return '보낼 메시지를 확인해 주세요.'
  return '온실에 연결하지 못했어요. 대화 기록을 다시 확인해 주세요.'
}

function Turn({ item, idolName, notice }: { item: ChatTurn; idolName: string; notice?: string }) {
  const photo = mediaUrl(item.photo_url, 'photos')
  return (
    <div className="chat-turn">
      <div className="chat-bubble chat-fan"><span className="sr-only">나</span><p>{item.message}</p></div>
      <div className="chat-bubble chat-idol">
        <span className="chat-speaker">{idolName}</span>
        {notice ? <p className="chat-notice" role="status">{notice}</p> : null}
        {item.reply ? <p>{item.reply}</p> : null}
        {photo ? (
          <Image className="chat-photo" src={photo} alt={`${idolName}이 보낸 사진`} width={360} height={400} unoptimized />
        ) : null}
      </div>
    </div>
  )
}

export function ChatPanel({
  idolName, initialTurns, historyUnavailable,
}: { idolName: string; initialTurns: ChatTurn[]; historyUnavailable: boolean }) {
  const [turns, setTurns] = useState(initialTurns)
  const [message, setMessage] = useState('')
  const [draft, setDraft] = useState<Draft | null>(null)
  const [pending, setPending] = useState<'send' | 'history' | null>(null)
  const [error, setError] = useState(historyUnavailable ? '대화 기록을 불러오지 못했어요.' : '')
  const [expired, setExpired] = useState(false)
  const active = useRef<AbortController | null>(null)
  const list = useRef<HTMLDivElement>(null)

  useEffect(() => () => active.current?.abort(), [])

  useEffect(() => {
    if (list.current) list.current.scrollTop = list.current.scrollHeight
  }, [turns, draft])

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const question = message.trim()
    if (!question || active.current || expired) return

    const controller = new AbortController()
    active.current = controller
    setPending('send')
    setError('')
    setMessage('')
    setDraft({ message: question, reply: '', photo_url: null, notice: '답변을 기다리고 있어요…' })

    try {
      const response = await fetch(CHAT_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify({ message: question }),
        signal: controller.signal,
      })
      if (!response.ok) {
        if (response.status === 401) setExpired(true)
        throw new Error(responseError(response.status))
      }
      if (!response.body || !response.headers.get('content-type')?.startsWith('text/event-stream')) {
        throw new Error('실시간 대화 응답을 읽지 못했어요.')
      }

      let reply = ''
      for await (const update of readChatEvents(response.body)) {
        if (update.name === 'tool_start') {
          setDraft({ message: question, reply, photo_url: null, notice: update.message })
        } else if (update.name === 'text_delta') {
          reply += update.text
          setDraft({ message: question, reply, photo_url: null, notice: '' })
        } else {
          setTurns((previous) => [...previous, { message: question, reply, photo_url: update.photoUrl }])
          setDraft(null)
        }
      }
    } catch (cause) {
      if (!controller.signal.aborted) {
        setError(cause instanceof SyntaxError ? '실시간 대화 응답을 읽지 못했어요.' :
          cause instanceof TypeError ? '온실 연결이 끊겼어요. 대화 기록을 다시 확인해 주세요.' :
          cause instanceof Error ? cause.message : '답변을 받지 못했어요.')
        setDraft((previous) => previous ? { ...previous, notice: '' } : null)
      }
    } finally {
      active.current = null
      if (!controller.signal.aborted) setPending(null)
    }
  }

  async function refreshHistory() {
    if (active.current || expired) return
    const controller = new AbortController()
    active.current = controller
    setPending('history')
    try {
      const response = await fetch(CHAT_URL, { cache: 'no-store', signal: controller.signal })
      if (!response.ok) {
        if (response.status === 401) setExpired(true)
        throw new Error(responseError(response.status))
      }
      const history: unknown = await response.json()
      if (!isChatHistory(history)) throw new Error('대화 기록을 읽지 못했어요.')
      setTurns(history)
      setDraft(null)
      setError('')
    } catch (cause) {
      if (!controller.signal.aborted) {
        setError(cause instanceof Error && !(cause instanceof TypeError) && !(cause instanceof SyntaxError)
          ? cause.message : '대화 기록을 불러오지 못했어요.')
      }
    } finally {
      active.current = null
      if (!controller.signal.aborted) setPending(null)
    }
  }

  const visibleTurns = draft ? [...turns, draft] : turns

  return (
    <section className="chat-panel" aria-labelledby="chat-heading">
      <h2 id="chat-heading">{idolName}과의 대화</h2>
      <div className="chat-list" ref={list}>
        {!visibleTurns.length && !error ? <p className="chat-empty">첫 인사를 건네 보세요.</p> : null}
        {visibleTurns.map((turn, index) => (
          <Turn key={index} item={turn} idolName={idolName} notice={index === turns.length ? draft?.notice : undefined} />
        ))}
      </div>

      {error ? (
        <div className="chat-error-actions">
          <p className="form-error" role="alert">{error}</p>
          {expired ? <Link className="quiet-button" href="/">로그인 화면</Link> : (
            <button className="quiet-button" type="button" onClick={refreshHistory} disabled={pending !== null}>
              {pending === 'history' ? '대화 기록 확인 중…' : '대화 기록 새로 확인'}
            </button>
          )}
        </div>
      ) : null}

      <form className="chat-form" onSubmit={send}>
        <label className="sr-only" htmlFor="fan-message">{idolName}에게 보낼 메시지</label>
        <input id="fan-message" value={message} onChange={(event) => setMessage(event.target.value)}
          placeholder={pending === 'send' ? '응답을 기다리는 중' : `${idolName}에게 말 걸기`}
          disabled={pending !== null || expired} required />
        <button className="primary-button" type="submit" disabled={pending !== null || expired || !message.trim()}>
          보내기
        </button>
      </form>
    </section>
  )
}
