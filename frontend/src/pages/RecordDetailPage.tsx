import { Link, useNavigate, useParams } from 'react-router'
import { BackButton } from '../components/BackButton'
import { useDeleteRecord, useRecord, useSymptoms } from '../features/records/api'
import {
  DURATION_OPTIONS,
  FATIGUE_OPTIONS,
  labelOf,
  MOOD_OPTIONS,
  OVERALL_OPTIONS,
  SEVERITY_OPTIONS,
  SLEEP_QUALITY_OPTIONS,
} from '../features/records/options'
import { formatDate, formatTime, monthOf } from '../lib/datetime'

const EMPTY_VALUE = '—'

/** S06 記録詳細。編集・削除ができる */
export function RecordDetailPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const record = useRecord(id)
  const symptoms = useSymptoms()
  const deleteRecord = useDeleteRecord(id)

  if (record.isError) {
    return <p className="error-text">{record.error.message}</p>
  }
  if (!record.data) {
    return <p className="status-text">読み込み中…</p>
  }

  const data = record.data
  const symptomName = (symptomId: number) =>
    symptoms.data?.find((symptom) => symptom.id === symptomId)?.name ?? ''

  function handleDelete() {
    if (!window.confirm('この記録を削除しますか？（元に戻せません）')) return
    // 削除後は、削除した記録の月の履歴画面（S05）へ戻る（企画書 4-2）
    const historyPath = `/history?month=${monthOf(data.record_date)}`
    deleteRecord.mutate(undefined, { onSuccess: () => navigate(historyPath, { replace: true }) })
  }

  return (
    <section className="page">
      <BackButton fallback={`/history?month=${monthOf(data.record_date)}`} />
      <h1>
        {formatDate(data.record_date)} {formatTime(data.recorded_at)}
      </h1>

      <dl className="card detail-list">
        <dt>総合的な体調</dt>
        <dd>{labelOf(OVERALL_OPTIONS, data.overall)}</dd>
        <dt>疲労度</dt>
        <dd>{labelOf(FATIGUE_OPTIONS, data.fatigue)}</dd>
        <dt>気分</dt>
        <dd>{labelOf(MOOD_OPTIONS, data.mood)}</dd>
        <dt>睡眠時間</dt>
        <dd>{data.sleep_hours != null ? `${data.sleep_hours}時間` : EMPTY_VALUE}</dd>
        <dt>睡眠の満足度</dt>
        <dd>{labelOf(SLEEP_QUALITY_OPTIONS, data.sleep_quality) || EMPTY_VALUE}</dd>
        <dt>症状</dt>
        <dd>
          {data.symptoms.length === 0 ? (
            EMPTY_VALUE
          ) : (
            <ul className="detail-symptoms">
              {data.symptoms.map((symptom) => (
                <li key={symptom.symptom_id}>
                  {symptomName(symptom.symptom_id)}：{labelOf(SEVERITY_OPTIONS, symptom.severity)}
                  {symptom.duration && `（${labelOf(DURATION_OPTIONS, symptom.duration)}）`}
                  {symptom.note && <span className="detail-note">{symptom.note}</span>}
                </li>
              ))}
            </ul>
          )}
        </dd>
        <dt>メモ</dt>
        <dd className="detail-note">{data.note ?? EMPTY_VALUE}</dd>
      </dl>

      <div className="button-row">
        <Link to={`/records/${id}/edit`} className="button-primary button-link">
          編集する
        </Link>
        <button
          type="button"
          className="button-danger"
          onClick={handleDelete}
          disabled={deleteRecord.isPending}
        >
          {deleteRecord.isPending ? '削除中…' : '削除する'}
        </button>
      </div>
      {deleteRecord.isError && <p className="error-text">{deleteRecord.error.message}</p>}
    </section>
  )
}
