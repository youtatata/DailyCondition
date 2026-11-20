import { Link } from 'react-router'
import { useRecordsByDate, useSymptoms } from '../features/records/api'
import { DAILY_RECORD_LIMIT } from '../features/records/options'
import { RecordListItem } from '../features/records/RecordListItem'
import { formatDate, todayJst } from '../lib/datetime'

/** S03 ホーム。今日の記録状況と記録一覧 */
export function HomePage() {
  const today = todayJst()
  const records = useRecordsByDate(today)
  const symptoms = useSymptoms()

  const count = records.data?.length ?? 0
  const isLimitReached = count >= DAILY_RECORD_LIMIT

  return (
    <section className="page">
      <h1>{formatDate(today)}</h1>

      <div className="card today-status">
        {records.isPending && <p className="status-text">読み込み中…</p>}
        {records.isError && <p className="error-text">{records.error.message}</p>}
        {records.data && (
          <p>{count === 0 ? 'まだ今日の記録はありません' : `今日の記録：${count}件`}</p>
        )}
        {isLimitReached ? (
          <p className="status-text">今日の記録は上限（{DAILY_RECORD_LIMIT}件）に達しました</p>
        ) : (
          <Link to="/records/new" className="button-primary button-link">
            記録する
          </Link>
        )}
      </div>

      {records.data && records.data.length > 0 && (
        <div className="card">
          <h2>今日の記録</h2>
          <ul className="record-list">
            {records.data.map((record) => (
              <RecordListItem key={record.id} record={record} symptoms={symptoms.data ?? []} />
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
