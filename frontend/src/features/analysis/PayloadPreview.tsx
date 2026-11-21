import { formatShortDate } from '../../lib/datetime'
import type { PayloadPeriod } from './api'

const NO_VALUE = '—'

function display(value: number | null | undefined): string {
  return value == null ? NO_VALUE : String(value)
}

function PeriodTable({ title, period }: { title: string; period: PayloadPeriod }) {
  const symptoms = Object.entries(period.symptom_counts)

  return (
    <div className="payload-period">
      <h3>
        {title}（{formatShortDate(period.start)}〜{formatShortDate(period.end)}）
      </h3>
      {period.daily.length === 0 ? (
        <p className="status-text">記録はありません</p>
      ) : (
        <div className="table-scroll">
          <table className="payload-table">
            <thead>
              <tr>
                <th>日付</th>
                <th>総合</th>
                <th>疲労</th>
                <th>気分</th>
                <th>睡眠</th>
                <th>満足度</th>
              </tr>
            </thead>
            <tbody>
              {period.daily.map((day) => (
                <tr key={day.date}>
                  <td>{formatShortDate(day.date)}</td>
                  <td>{display(day.overall_avg)}</td>
                  <td>{display(day.fatigue_avg)}</td>
                  <td>{display(day.mood_avg)}</td>
                  <td>{display(day.sleep_hours)}</td>
                  <td>{display(day.sleep_quality)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="payload-symptoms">
        症状の回数：
        {symptoms.length === 0
          ? 'なし'
          : symptoms.map(([name, count]) => `${name} ${count}回`).join('、')}
      </p>
    </div>
  )
}

/** AI へ送信する内容を、そのまま表で確認できるようにする（企画書 3-5） */
export function PayloadPreview({
  current,
  previous,
}: {
  current: PayloadPeriod
  previous: PayloadPeriod
}) {
  return (
    <>
      <PeriodTable title="直近7日間" period={current} />
      <PeriodTable title="その前の7日間" period={previous} />
    </>
  )
}
