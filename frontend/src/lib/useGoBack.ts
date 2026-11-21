import { useLocation, useNavigate } from 'react-router'

/** アプリを直接開いた最初の画面に React Router が付ける key */
const FIRST_ENTRY_KEY = 'default'

/** 前の画面へ戻る。URL を直接開いて戻り先がない場合は fallback へ移動する */
export function useGoBack(fallback: string) {
  const navigate = useNavigate()
  const location = useLocation()

  return () => {
    if (location.key === FIRST_ENTRY_KEY) {
      navigate(fallback, { replace: true })
    } else {
      navigate(-1)
    }
  }
}
