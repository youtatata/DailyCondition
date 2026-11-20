import { useQuery } from '@tanstack/react-query'
import { apiGet } from '../../lib/apiClient'
import type { components } from '../../lib/apiSchema'

export type Stats = components['schemas']['StatsOut']
export type DailyStat = components['schemas']['DailyStat']
export type SymptomCount = components['schemas']['SymptomCount']

export type StatsDays = 7 | 30

/** グラフ用の集計。記録を作成・更新・削除すると取得し直す（キーが 'records' から始まるため） */
export function useStats(days: StatsDays) {
  return useQuery({
    queryKey: ['records', 'stats', days],
    queryFn: () => apiGet<Stats>(`/api/v1/stats?days=${days}`),
  })
}
