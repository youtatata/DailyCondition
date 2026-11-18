import { AuthError } from '@supabase/supabase-js'

export const MIN_PASSWORD_LENGTH = 8

/** Supabase Auth のエラーコードと、画面に表示する日本語メッセージの対応 */
const AUTH_ERROR_MESSAGES: Record<string, string> = {
  invalid_credentials: 'メールアドレスまたはパスワードが正しくありません',
  user_already_exists: 'このメールアドレスはすでに登録されています',
  email_exists: 'このメールアドレスはすでに登録されています',
  weak_password: `パスワードは${MIN_PASSWORD_LENGTH}文字以上で設定してください`,
  email_address_invalid: 'メールアドレスの形式が正しくありません',
  validation_failed: '入力内容に誤りがあります',
  signup_disabled: '現在、新規登録を受け付けていません',
  over_request_rate_limit: '短時間に操作が集中しています。しばらく待ってから再度お試しください',
}

const DEFAULT_AUTH_ERROR_MESSAGE = 'エラーが発生しました。時間をおいて再度お試しください'

export function toAuthErrorMessage(error: unknown): string {
  if (error instanceof AuthError && error.code) {
    return AUTH_ERROR_MESSAGES[error.code] ?? DEFAULT_AUTH_ERROR_MESSAGE
  }
  return DEFAULT_AUTH_ERROR_MESSAGE
}
