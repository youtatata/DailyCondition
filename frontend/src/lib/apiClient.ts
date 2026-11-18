import { env } from './env'
import { supabase } from './supabase'

/** API 呼び出しのタイムアウト（ミリ秒）。Render のスリープ復帰を考慮して長めにとる。 */
const REQUEST_TIMEOUT_MS = 60_000
const HTTP_UNAUTHORIZED = 401
const DEFAULT_ERROR_MESSAGE = '通信エラーが発生しました。時間をおいて再度お試しください'

/** API が返すエラー（docs/api-design.md 1-3）。message は画面にそのまま表示できる。 */
export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

type ErrorBody = { error?: { code?: string; message?: string } }

async function toApiError(response: Response): Promise<ApiError> {
  const body = (await response.json().catch(() => ({}))) as ErrorBody
  return new ApiError(
    response.status,
    body.error?.code ?? 'UNKNOWN_ERROR',
    body.error?.message ?? DEFAULT_ERROR_MESSAGE,
  )
}

async function authHeader(): Promise<Record<string, string>> {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  return token ? { Authorization: `Bearer ${token}` } : {}
}

/** GET リクエストを送り、JSON を返す。ログイン中はアクセストークンを自動で付ける。 */
export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${env.apiBaseUrl}${path}`, {
    headers: await authHeader(),
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  })
  if (!response.ok) {
    if (response.status === HTTP_UNAUTHORIZED) {
      // トークンが無効になっている。ログアウトするとログイン画面へ移動する
      await supabase.auth.signOut()
    }
    throw await toApiError(response)
  }
  return (await response.json()) as T
}
