import { createContext, useContext } from 'react'
import type { Session } from '@supabase/supabase-js'

export type AuthState = {
  /** ログイン中のセッション。未ログインは null */
  session: Session | null
  /** 起動直後、保存済みのセッションを読み込んでいる間は true */
  isLoading: boolean
}

export const AuthContext = createContext<AuthState | null>(null)

export function useAuth(): AuthState {
  const state = useContext(AuthContext)
  if (!state) {
    throw new Error('useAuth は AuthProvider の内側で使ってください')
  }
  return state
}
