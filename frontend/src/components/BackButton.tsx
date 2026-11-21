import { useGoBack } from '../lib/useGoBack'

/** 画面上部の「戻る」。戻り先がない場合は fallback へ移動する */
export function BackButton({ fallback }: { fallback: string }) {
  const goBack = useGoBack(fallback)

  return (
    <button type="button" className="back-button" onClick={goBack}>
      ‹ 戻る
    </button>
  )
}
