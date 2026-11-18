import type { ReactNode } from 'react'
import { Navigate } from 'react-router'
import { useAuth } from './AuthContext'

/** ログインが必要な画面を囲む。未ログインならログイン画面へ移動する。 */
export function RequireAuth({ children }: { children: ReactNode }) {
  const { session, isLoading } = useAuth()

  if (isLoading) {
    return <p className="status-text">読み込み中…</p>
  }
  if (!session) {
    return <Navigate to="/login" replace />
  }
  return children
}

/** ログイン画面・登録画面を囲む。ログイン済みならホームへ移動する。 */
export function GuestOnly({ children }: { children: ReactNode }) {
  const { session, isLoading } = useAuth()

  if (isLoading) {
    return <p className="status-text">読み込み中…</p>
  }
  if (session) {
    return <Navigate to="/" replace />
  }
  return children
}
