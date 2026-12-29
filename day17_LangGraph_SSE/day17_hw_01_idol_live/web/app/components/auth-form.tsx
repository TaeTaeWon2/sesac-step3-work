'use client'

import Link from 'next/link'
import { useActionState } from 'react'
import { signIn, signUp, type FormState } from '../actions'

const initialState: FormState = {}

export function AuthForm({ mode }: { mode: 'login' | 'signup' }) {
  const joining = mode === 'signup'
  const [state, submit, pending] = useActionState(joining ? signUp : signIn, initialState)

  if (state.joined) {
    return (
      <div className="form-result" role="status">
        <p>팬 계정을 만들었어요. 가입한 아이디로 로그인해 주세요.</p>
        <Link className="primary-button" href="/">로그인으로 이동</Link>
      </div>
    )
  }

  return (
    <form className="account-form" action={submit} aria-busy={pending}>
      <fieldset disabled={pending}>
        {joining ? (
          <div className="form-field">
            <label htmlFor="nickname">닉네임</label>
            <input id="nickname" name="nickname" autoComplete="nickname" required defaultValue={state.nickname} />
          </div>
        ) : null}
        <div className="form-field">
          <label htmlFor="username">아이디</label>
          <input id="username" name="username" autoComplete="username" autoCapitalize="none" spellCheck={false} required defaultValue={state.username} />
        </div>
        <div className="form-field">
          <label htmlFor="password">비밀번호</label>
          <input id="password" name="password" type="password" autoComplete={joining ? 'new-password' : 'current-password'} required />
        </div>
        {state.error ? <p className="form-error" role="alert">{state.error}</p> : null}
        <button className="primary-button" type="submit">
          {pending ? '처리하는 중…' : joining ? '가입하기' : '로그인'}
        </button>
      </fieldset>
    </form>
  )
}
