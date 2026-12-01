import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiGet, apiPost } from '../../lib/apiClient'
import type { components } from '../../lib/apiSchema'

export type Analysis = components['schemas']['AnalysisOut']
export type AnalysisStatus = components['schemas']['AnalysisStatusOut']
export type AnalysisPayload = components['schemas']['AnalysisPayload']
export type Suggestion = components['schemas']['Suggestion']
export type Weather = components['schemas']['Weather']
export type PayloadPeriod = components['schemas']['PayloadPeriod']

// キーが 'records' から始まるため、記録を変更すると送信内容も取得し直される
const ANALYSIS_KEY = ['records', 'analysis'] as const

export function useAnalysisStatus() {
  return useQuery({
    queryKey: ANALYSIS_KEY,
    queryFn: () => apiGet<AnalysisStatus>('/api/v1/analysis'),
  })
}

export function useRunAnalysis() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => apiPost<Analysis>('/api/v1/analysis', { consent: true }),
    // 失敗時も実行可否が変わることがあるため（他の端末で実行済みなど）取得し直す
    onSettled: () => queryClient.invalidateQueries({ queryKey: ANALYSIS_KEY }),
  })
}
