import { useState } from 'react'
import { Link } from 'react-router'
import { useAuth } from '../features/auth/AuthContext'
import { apiDelete } from '../lib/apiClient'
import { supabase } from '../lib/supabase'

/** 誤操作を防ぐため、この文字を入力しないと退会できない */
const DELETE_CONFIRM_TEXT = '退会する'

/** S09 設定 */
export function SettingsPage() {
  const { session } = useAuth()
  const [isSigningOut, setIsSigningOut] = useState(false)
  const [confirmText, setConfirmText] = useState('')
  const [isDeleting, setIsDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)

  async function handleSignOut() {
    setIsSigningOut(true)
    await supabase.auth.signOut()
    // ログアウトすると RequireAuth がログイン画面へ移動させる
  }

  async function handleDeleteAccount() {
    if (!window.confirm('アカウントと全ての記録を削除します。元に戻せません。よろしいですか？')) {
      return
    }
    setDeleteError(null)
    setIsDeleting(true)
    try {
      await apiDelete('/api/v1/me')
      // ユーザーはサーバーから削除済みのため、この端末のログイン情報だけを消す
      await supabase.auth.signOut({ scope: 'local' })
    } catch (error) {
      setDeleteError(error instanceof Error ? error.message : '退会処理に失敗しました')
      setIsDeleting(false)
    }
  }

  return (
    <section className="page">
      <h1>設定</h1>
      <div className="card settings-card">
        <p className="status-text">ログイン中：{session?.user.email}</p>
        <button
          type="button"
          className="button-secondary"
          onClick={handleSignOut}
          disabled={isSigningOut}
        >
          ログアウト
        </button>
      </div>

      <div className="card settings-card">
        <h2>サービスについて</h2>
        <Link to="/privacy">利用上の注意・プライバシー</Link>
      </div>

      <div className="card settings-card">
        <h2>退会</h2>
        <p>アカウントと、記録・AI分析結果をすべて削除します。元に戻せません。</p>
        <label className="field">
          確認のため「{DELETE_CONFIRM_TEXT}」と入力してください
          <input
            type="text"
            autoComplete="off"
            value={confirmText}
            onChange={(e) => setConfirmText(e.target.value)}
          />
        </label>
        {deleteError && (
          <p className="error-text" role="alert">
            {deleteError}
          </p>
        )}
        <button
          type="button"
          className="button-danger"
          onClick={handleDeleteAccount}
          disabled={confirmText !== DELETE_CONFIRM_TEXT || isDeleting}
        >
          {isDeleting ? '退会処理中…' : '退会する'}
        </button>
      </div>
    </section>
  )
}
