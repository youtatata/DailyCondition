import { useState } from 'react'
import { useNavigate } from 'react-router'
import { BackButton } from '../components/BackButton'
import { useCreateRecord, useRecordsByDate, useSymptoms } from '../features/records/api'
import { emptyFormState, recordDateOf } from '../features/records/formState'
import { RecordForm } from '../features/records/RecordForm'

/** S04 記録作成。保存後はホームへ戻る */
export function RecordNewPage() {
  const navigate = useNavigate()
  const [initialState] = useState(emptyFormState)
  const symptoms = useSymptoms()
  // その日の最初の記録かどうか（睡眠の項目を開いておくかの判定に使う）
  const sameDayRecords = useRecordsByDate(recordDateOf(initialState))
  const createRecord = useCreateRecord()

  if (symptoms.isError || sameDayRecords.isError) {
    return <p className="error-text">{(symptoms.error ?? sameDayRecords.error)?.message}</p>
  }
  if (!symptoms.data || !sameDayRecords.data) {
    return <p className="status-text">読み込み中…</p>
  }

  return (
    <section className="page">
      <BackButton fallback="/" />
      <h1>記録する</h1>
      <RecordForm
        initialState={initialState}
        symptoms={symptoms.data}
        sleepOpenByDefault={sameDayRecords.data.length === 0}
        submitLabel="保存する"
        isSubmitting={createRecord.isPending}
        submitError={createRecord.error}
        onSubmit={(input) => createRecord.mutate(input, { onSuccess: () => navigate('/', { replace: true }) })}
      />
    </section>
  )
}
