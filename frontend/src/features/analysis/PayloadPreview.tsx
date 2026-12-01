import { formatShortDate } from '../../lib/datetime'
import type { AnalysisPayload, PayloadPeriod } from './api'
import { weatherLabel } from './weather'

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

function PayloadList({ title, items }: { title: string; items: string[] }) {
  if (items.length === 0) return null
  return (
    <div className="payload-period">
      <h3>{title}</h3>
      <ul className="payload-list">
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  )
}

/** AI へ送信する内容を、そのまま確認できるようにする（企画書 3-5） */
export function PayloadPreview({ payload }: { payload: AnalysisPayload }) {
  return (
    <>
      <PeriodTable title="直近7日間" period={payload.current_period} />
      <PeriodTable title="その前の7日間" period={payload.previous_period} />
      <PayloadList title="体調天気" items={payload.weather ? [weatherLabel(payload.weather)] : []} />
      <PayloadList title="比較結果" items={payload.insights} />
      <PayloadList title="前回の提案の種類" items={payload.previous_advice_categories} />
    </>
  )
}
