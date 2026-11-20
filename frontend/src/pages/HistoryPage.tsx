import { useEffect } from 'react'
import { useSearchParams } from 'react-router'
import { useRecordsByMonth, useSymptoms, type RecordData } from '../features/records/api'
import { RecordListItem } from '../features/records/RecordListItem'
import {
  currentMonthJst,
  formatDate,
  formatMonth,
  isValidMonth,
  monthOf,
  shiftMonth,
  todayJst,
} from '../lib/datetime'

/** 日付ごとのまとまり。日付は新しい順、同じ日の記録は時刻の早い順（企画書 3-3） */
type DayGroup = { date: string; records: RecordData[] }

function groupByDate(records: RecordData[]): DayGroup[] {
  const groups = new Map<string, RecordData[]>()
  for (const record of records) {
    // API は記録日時の昇順で返すため、そのまま追加すれば日の中は時系列になる
    groups.set(record.record_date, [...(groups.get(record.record_date) ?? []), record])
  }
  return [...groups.entries()]
    .map(([date, dayRecords]) => ({ date, records: dayRecords }))
    .sort((a, b) => b.date.localeCompare(a.date))
}

const dayElementId = (date: string) => `day-${date}`

/** 表示する月。URL の値が不正・未来の月なら今月にする */
function resolveMonth(value: string | null, thisMonth: string): string {
  return value && isValidMonth(value) && value <= thisMonth ? value : thisMonth
}

/** S05 履歴。月単位で日別に記録を表示する。表示中の月・指定した日は URL に持たせる */
export function HistoryPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const thisMonth = currentMonthJst()
  const month = resolveMonth(searchParams.get('month'), thisMonth)
  const targetDate = searchParams.get('date')
  const records = useRecordsByMonth(month)
  const symptoms = useSymptoms()

  const groups = records.data ? groupByDate(records.data) : []
  const hasTargetRecords = groups.some((group) => group.date === targetDate)

  // 日付を指定した場合は、その日の記録までスクロールする
  useEffect(() => {
    if (!targetDate || !hasTargetRecords) return
    document.getElementById(dayElementId(targetDate))?.scrollIntoView({ behavior: 'smooth' })
  }, [targetDate, hasTargetRecords])

  function showMonth(newMonth: string) {
    setSearchParams({ month: newMonth }, { replace: true })
  }

  function showDate(date: string) {
    if (!date) {
      showMonth(month)
      return
    }
    setSearchParams({ month: monthOf(date), date }, { replace: true })
  }

  return (
    <section className="page">
      <h1>履歴</h1>

      <div className="card history-controls">
        <div className="month-nav">
          <button
            type="button"
            className="button-secondary"
            onClick={() => showMonth(shiftMonth(month, -1))}
          >
            ‹ 前の月
          </button>
          <span className="month-label">{formatMonth(month)}</span>
          <button
            type="button"
            className="button-secondary"
            onClick={() => showMonth(shiftMonth(month, 1))}
            disabled={month >= thisMonth}
          >
            次の月 ›
          </button>
        </div>
        <label className="field">
          日付を指定
          <input
            type="date"
            max={todayJst()}
            value={targetDate ?? ''}
            onChange={(e) => showDate(e.target.value)}
          />
        </label>
      </div>

      {records.isPending && <p className="status-text">読み込み中…</p>}
      {records.isError && <p className="error-text">{records.error.message}</p>}
      {records.data && targetDate && !hasTargetRecords && (
        <p className="status-text">{formatDate(targetDate)}の記録はありません</p>
      )}
      {records.data && groups.length === 0 && (
        <p className="status-text">この月の記録はありません</p>
      )}

      {groups.map((group) => (
        <section
          key={group.date}
          id={dayElementId(group.date)}
          className={`card history-day${group.date === targetDate ? ' is-target' : ''}`}
        >
          <h2>
            {formatDate(group.date)}
            <span className="day-count">{group.records.length}件</span>
          </h2>
          <ul className="record-list">
            {group.records.map((record) => (
              <RecordListItem key={record.id} record={record} symptoms={symptoms.data ?? []} />
            ))}
          </ul>
        </section>
      ))}
    </section>
  )
}
