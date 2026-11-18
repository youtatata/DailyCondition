import { createClient } from '@supabase/supabase-js'
import { env } from './env'

/** Supabase クライアント。フロントエンドでは認証（Auth）にのみ使い、DB には直接アクセスしない。 */
export const supabase = createClient(env.supabaseUrl, env.supabasePublishableKey)
