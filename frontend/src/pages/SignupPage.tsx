import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { supabase } from '../lib/supabase'
import { MIN_PASSWORD_LENGTH, toAuthErrorMessage } from '../features/auth/authErrors'

/** S02 新規登録 */
export function SignupPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [hasAgreed, setHasAgreed] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage(null)
    setIsSubmitting(true)
    const { error } = await supabase.auth.signUp({ email, password })
    setIsSubmitting(false)
    if (error) {
      setErrorMessage(toAuthErrorMessage(error))
    }
    // メール確認は無効のため、成功するとそのままログイン状態になりホームへ移動する
  }

  return (
    <main className="auth-page">
      <h1 className="app-title">Daily Condition</h1>
      <form className="card form" onSubmit={handleSubmit}>
        <h2>新規登録</h2>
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
          パスワード（{MIN_PASSWORD_LENGTH}文字以上）
          <input
            type="password"
            autoComplete="new-password"
            required
            minLength={MIN_PASSWORD_LENGTH}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>

        <div className="notice">
          <p>ご利用の前にご確認ください。</p>
          <ul>
            <li>本サービスは体調の記録・振り返りを目的としたもので、医療的な診断は行いません。</li>
            <li>記録した内容はクラウド上に保存されます。</li>
            <li>AI分析を実行した場合のみ、記録の集計値を外部のAIサービスへ送信します。</li>
            <li>開発者（管理者）は保存されたデータを閲覧できる立場にあります。</li>
          </ul>
          <p>
            詳しくは
            <Link to="/privacy" target="_blank" rel="noreferrer">
              利用上の注意・プライバシー
            </Link>
            をご確認ください。
          </p>
        </div>
        <label className="checkbox">
          <input
            type="checkbox"
            checked={hasAgreed}
            onChange={(e) => setHasAgreed(e.target.checked)}
          />
          上記の内容に同意する
        </label>

        {errorMessage && <p className="error-text">{errorMessage}</p>}
        <button type="submit" className="button-primary" disabled={!hasAgreed || isSubmitting}>
          {isSubmitting ? '登録中…' : '登録する'}
        </button>
      </form>
      <p className="auth-switch">
        登録済みの方は <Link to="/login">ログイン</Link>
      </p>
    </main>
  )
}
