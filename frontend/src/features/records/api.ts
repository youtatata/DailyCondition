import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiDelete, apiGet, apiPost, apiPut } from '../../lib/apiClient'
import type { components } from '../../lib/apiSchema'

// 型は API 仕様から自動生成したもの（npm run gen:api）
export type RecordData = components['schemas']['RecordOut']
export type RecordInput = components['schemas']['RecordInput']
export type RecordSymptomInput = components['schemas']['RecordSymptomInput']
export type Symptom = components['schemas']['SymptomOut']

type RecordList = components['schemas']['RecordListOut']
type SymptomList = components['schemas']['SymptomListOut']

const recordKeys = {
  all: ['records'] as const,
  byDate: (date: string) => ['records', 'date', date] as const,
  byMonth: (month: string) => ['records', 'month', month] as const,
  detail: (id: string) => ['records', 'detail', id] as const,
}

/** 症状マスタ。変わらないデータなので取得し直さない */
export function useSymptoms() {
  return useQuery({
    queryKey: ['symptoms'],
    queryFn: () => apiGet<SymptomList>('/api/v1/symptoms'),
    select: (data) => data.items,
    staleTime: Infinity,
  })
}

export function useRecordsByDate(date: string) {
  return useQuery({
    queryKey: recordKeys.byDate(date),
    queryFn: () => apiGet<RecordList>(`/api/v1/records?date=${date}`),
    select: (data) => data.items,
  })
}

/** 月単位の記録（記録日時の昇順） */
export function useRecordsByMonth(month: string) {
  return useQuery({
    queryKey: recordKeys.byMonth(month),
    queryFn: () => apiGet<RecordList>(`/api/v1/records?month=${month}`),
    select: (data) => data.items,
  })
}

export function useRecord(id: string) {
  return useQuery({
    queryKey: recordKeys.detail(id),
    queryFn: () => apiGet<RecordData>(`/api/v1/records/${id}`),
  })
}

/** 作成・更新・削除のあとは、記録に関するデータをすべて取得し直す */
function useInvalidateRecords() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: recordKeys.all })
}

export function useCreateRecord() {
  const invalidate = useInvalidateRecords()
  return useMutation({
    mutationFn: (input: RecordInput) => apiPost<RecordData>('/api/v1/records', input),
    onSuccess: invalidate,
  })
}

export function useUpdateRecord(id: string) {
  const invalidate = useInvalidateRecords()
  return useMutation({
    mutationFn: (input: RecordInput) => apiPut<RecordData>(`/api/v1/records/${id}`, input),
    onSuccess: invalidate,
  })
}

export function useDeleteRecord(id: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => apiDelete(`/api/v1/records/${id}`),
    onSuccess: () => {
      // 削除した記録の詳細は取得し直さない（表示中の詳細画面で 404 になるため）
      const deletedKey = recordKeys.detail(id)
      return queryClient.invalidateQueries({
        queryKey: recordKeys.all,
        predicate: (query) => query.queryKey.join('/') !== deletedKey.join('/'),
      })
    },
  })
}
