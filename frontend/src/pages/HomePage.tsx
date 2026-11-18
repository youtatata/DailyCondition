import { useQuery } from '@tanstack/react-query'
import { apiGet } from '../lib/apiClient'

type Symptom = {
  id: number
  code: string
  name: string
  sort_order: number
  requires_note: boolean
}

/** S03 ホーム（仮）。工程7で記録機能に置き換える。現在は認証付き API の疎通確認用。 */
export function HomePage() {
  const symptoms = useQuery({
    queryKey: ['symptoms'],
    queryFn: () => apiGet<{ items: Symptom[] }>('/api/v1/symptoms'),
  })

  return (
    <section>
      <h1>ホーム</h1>
      <div className="card">
        <h2>症状マスタ（接続確認用）</h2>
        {symptoms.isPending && <p className="status-text">読み込み中…</p>}
        {symptoms.isError && <p className="error-text">{symptoms.error.message}</p>}
        {symptoms.data && (
          <ul>
            {symptoms.data.items.map((symptom) => (
              <li key={symptom.id}>{symptom.name}</li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
