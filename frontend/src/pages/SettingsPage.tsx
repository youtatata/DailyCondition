import { useState } from 'react'
import { supabase } from '../lib/supabase'
import { useAuth } from '../features/auth/AuthContext'

/** S09 設定 */
export function SettingsPage() {
  const { session } = useAuth()
  const [isSigningOut, setIsSigningOut] = useState(false)

  async function handleSignOut() {
    setIsSigningOut(true)
    await supabase.auth.signOut()
    // ログアウトすると RequireAuth がログイン画面へ移動させる
  }

  return (
    <section>
      <h1>設定</h1>
      <div className="card">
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
    </section>
  )
}
