import { useParams } from 'react-router'
import { BackButton } from '../components/BackButton'
import { useRecord, useSymptoms, useUpdateRecord } from '../features/records/api'
import { formStateFromRecord } from '../features/records/formState'
import { RecordForm } from '../features/records/RecordForm'
import { useGoBack } from '../lib/useGoBack'

/** S04 記録編集。保存後は記録詳細へ戻る */
export function RecordEditPage() {
  const { id = '' } = useParams()
  const detailPath = `/records/${id}`
  // 保存後は詳細へ戻す（履歴に編集画面を残さない）
  const goBack = useGoBack(detailPath)
  const record = useRecord(id)
  const symptoms = useSymptoms()
  const updateRecord = useUpdateRecord(id)

  if (record.isError || symptoms.isError) {
    return <p className="error-text">{(record.error ?? symptoms.error)?.message}</p>
  }
  if (!record.data || !symptoms.data) {
    return <p className="status-text">読み込み中…</p>
  }

  const hasSleep = record.data.sleep_hours != null || record.data.sleep_quality != null

  return (
    <section className="page">
      <BackButton fallback={detailPath} />
      <h1>記録を編集</h1>
      <RecordForm
        initialState={formStateFromRecord(record.data)}
        symptoms={symptoms.data}
        sleepOpenByDefault={hasSleep}
        submitLabel="更新する"
        isSubmitting={updateRecord.isPending}
        submitError={updateRecord.error}
        onSubmit={(input) => updateRecord.mutate(input, { onSuccess: goBack })}
      />
    </section>
  )
}
