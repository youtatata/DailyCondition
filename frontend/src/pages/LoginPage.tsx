import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { supabase } from '../lib/supabase'
import { toAuthErrorMessage } from '../features/auth/authErrors'

/** S01 ログイン */
export function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage(null)
    setIsSubmitting(true)
    const { error } = await supabase.auth.signInWithPassword({ email, password })
    setIsSubmitting(false)
    if (error) {
      setErrorMessage(toAuthErrorMessage(error))
    }
    // 成功時は AuthProvider がセッションを受け取り、GuestOnly がホームへ移動させる
  }

  return (
    <main className="auth-page">
      <h1 className="app-title">Daily Condition</h1>
      <form className="card form" onSubmit={handleSubmit}>
        <h2>ログイン</h2>
        <label className="field">
          メールアドレス
          <input
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="field">
          パスワード
          <input
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {errorMessage && <p className="error-text">{errorMessage}</p>}
        <button type="submit" className="button-primary" disabled={isSubmitting}>
          {isSubmitting ? 'ログイン中…' : 'ログイン'}
        </button>
      </form>
      <p className="auth-switch">
        はじめての方は <Link to="/signup">新規登録</Link>
      </p>
    </main>
  )
}
