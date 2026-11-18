import { env } from './env'

/** API 呼び出しのタイムアウト（ミリ秒）。Render のスリープ復帰を考慮して長めにとる。 */
const REQUEST_TIMEOUT_MS = 60_000

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

/** GET リクエストを送り、JSON を返す。 */
export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${env.apiBaseUrl}${path}`, {
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
  })
  if (!response.ok) {
    throw new ApiError(response.status, `API エラー（${response.status}）`)
  }
  return (await response.json()) as T
}
