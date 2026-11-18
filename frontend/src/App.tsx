import { useQuery } from '@tanstack/react-query'
import { apiGet } from './lib/apiClient'

type HealthResponse = { status: string }

/** 環境構築の確認用画面。工程5（認証）で本来の画面構成に置き換える。 */
function App() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => apiGet<HealthResponse>('/health'),
  })

  return (
    <main>
      <h1>Daily Condition</h1>
      <p>バックエンド接続状態：{renderHealth(health)}</p>
    </main>
  )
}

function renderHealth(health: { isPending: boolean; isError: boolean; data?: HealthResponse }) {
  if (health.isPending) return '確認中…'
  if (health.isError) return <span style={{ color: 'var(--color-error)' }}>接続できません</span>
  return <span style={{ color: 'var(--color-success)' }}>{health.data?.status}</span>
}

export default App
