import { useEffect, useState, type ReactNode } from 'react'
import type { Session } from '@supabase/supabase-js'
import { useQueryClient } from '@tanstack/react-query'
import { supabase } from '../../lib/supabase'
import { AuthContext } from './AuthContext'

/** Supabase のログイン状態をアプリ全体に配る。 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const queryClient = useQueryClient()

  useEffect(() => {
    // 初回通知（INITIAL_SESSION）で保存済みのセッションが読み込まれる
    const { data } = supabase.auth.onAuthStateChange((event, newSession) => {
      setSession(newSession)
      setIsLoading(false)
      if (event === 'SIGNED_OUT') {
        // 前のユーザーのデータが画面に残らないようにする
        queryClient.clear()
      }
    })
    return () => data.subscription.unsubscribe()
  }, [queryClient])

  return <AuthContext value={{ session, isLoading }}>{children}</AuthContext>
}
