import { useEffect, useState } from 'react'
import { useIsFetching, useIsMutating } from '@tanstack/react-query'

/** この時間を超えても応答がなければ、サーバーの起動待ちとみなす（api-design 5-2） */
const SLOW_RESPONSE_MS = 5_000

/**
 * API の応答が遅いときに「サーバーを起動しています」と表示する。
 * サーバー（Render）は一定時間アクセスがないと停止し、次のアクセス時の起動に数十秒かかるため。
 */
export function ServerWakeNotice() {
  const isBusy = useIsFetching() + useIsMutating() > 0
  const [isSlow, setIsSlow] = useState(false)

  useEffect(() => {
    if (!isBusy) return
    const timer = setTimeout(() => setIsSlow(true), SLOW_RESPONSE_MS)
    return () => {
      clearTimeout(timer)
      setIsSlow(false)
    }
  }, [isBusy])

  if (!isSlow) return null
  return (
    <p className="wake-notice" role="status">
      サーバーを起動しています。1分ほどかかることがあります…
    </p>
  )
}
