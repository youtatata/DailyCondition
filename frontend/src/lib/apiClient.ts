import { env } from './env'
import { supabase } from './supabase'

/** API 呼び出しのタイムアウト（ミリ秒）。Render のスリープ復帰を考慮して長めにとる。 */
const REQUEST_TIMEOUT_MS = 60_000
const HTTP_UNAUTHORIZED = 401
const HTTP_NO_CONTENT = 204
const DEFAULT_ERROR_MESSAGE = '通信エラーが発生しました。時間をおいて再度お試しください'

export type ErrorDetail = { field: string; message: string }

/** API が返すエラー（docs/api-design.md 1-3）。message は画面にそのまま表示できる。 */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: ErrorDetail[]

  constructor(status: number, code: string, message: string, details: ErrorDetail[] = []) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

type ErrorBody = { error?: { code?: string; message?: string; details?: ErrorDetail[] } }

async function toApiError(response: Response): Promise<ApiError> {
  const body = (await response.json().catch(() => ({}))) as ErrorBody
  return new ApiError(
    response.status,
    body.error?.code ?? 'UNKNOWN_ERROR',
    body.error?.message ?? DEFAULT_ERROR_MESSAGE,
    body.error?.details,
  )
}

async function authHeader(): Promise<Record<string, string>> {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token
  return token ? { Authorization: `Bearer ${token}` } : {}
}

type Method = 'GET' | 'POST' | 'PUT' | 'DELETE'

/** API にリクエストを送り、JSON を返す。ログイン中はアクセストークンを自動で付ける。 */
async function request<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const headers = await authHeader()
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }
  const response = await fetch(`${env.apiBaseUrl}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  })
  if (!response.ok) {
    if (response.status === HTTP_UNAUTHORIZED) {
      // トークンが無効になっている。ログアウトするとログイン画面へ移動する
      await supabase.auth.signOut()
    }
    throw await toApiError(response)
  }
  if (response.status === HTTP_NO_CONTENT) {
    return undefined as T
  }
  return (await response.json()) as T
}

export const apiGet = <T>(path: string) => request<T>('GET', path)
export const apiPost = <T>(path: string, body: unknown) => request<T>('POST', path, body)
export const apiPut = <T>(path: string, body: unknown) => request<T>('PUT', path, body)
export const apiDelete = (path: string) => request<void>('DELETE', path)
