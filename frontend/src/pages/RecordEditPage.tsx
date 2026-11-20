import { useNavigate, useParams } from 'react-router'
import { useRecord, useSymptoms, useUpdateRecord } from '../features/records/api'
import { formStateFromRecord } from '../features/records/formState'
import { RecordForm } from '../features/records/RecordForm'

/** S04 記録編集。保存後は記録詳細へ戻る */
export function RecordEditPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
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
      <h1>記録を編集</h1>
      <RecordForm
        initialState={formStateFromRecord(record.data)}
        symptoms={symptoms.data}
        sleepOpenByDefault={hasSleep}
        submitLabel="更新する"
        isSubmitting={updateRecord.isPending}
        submitError={updateRecord.error}
        onSubmit={(input) =>
          updateRecord.mutate(input, { onSuccess: () => navigate(`/records/${id}`) })
        }
      />
    </section>
  )
}
