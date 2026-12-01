import { useState } from 'react'
import { Link } from 'react-router'
import { ChoiceGroup } from '../components/ChoiceGroup'
import type { Option } from '../features/records/options'
import { useStats, type StatsDays } from '../features/stats/api'
import { ConditionHeatmap } from '../features/stats/ConditionHeatmap'
import { ConditionSmallCharts } from '../features/stats/ConditionSmallCharts'
import { SleepChart } from '../features/stats/SleepChart'
import { SymptomChart } from '../features/stats/SymptomChart'
import { formatDate } from '../lib/datetime'

/** グラフを表示するのに必要な、期間内の記録日数（企画書 3-4） */
const MIN_RECORDED_DAYS = 3

const PERIOD_OPTIONS: Option<StatsDays>[] = [
  { value: 7, label: '7日間' },
  { value: 30, label: '30日間' },
]

/** S07 グラフ。直近7日・30日の体調の一覧、体調推移、睡眠と体調、症状の発生頻度 */
export function StatsPage() {
  const [days, setDays] = useState<StatsDays>(7)
  const stats = useStats(days)

  return (
    <section className="page">
      <h1>グラフ</h1>
      <ChoiceGroup
        label="期間"
        options={PERIOD_OPTIONS}
        value={days}
        onChange={(value) => {
          if (value) setDays(value)
        }}
      />

      {stats.isPending && <p className="status-text">読み込み中…</p>}
      {stats.isError && <p className="error-text">{stats.error.message}</p>}

      {stats.data && (
        <>
          <p className="status-text">
            {formatDate(stats.data.period.start)} 〜 {formatDate(stats.data.period.end)}
            （記録した日：{stats.data.recorded_days}日）
          </p>

          {stats.data.recorded_days < MIN_RECORDED_DAYS ? (
            <div className="card today-status">
              <p>
                グラフを表示するには、期間内に{MIN_RECORDED_DAYS}日以上の記録が必要です。
                毎日の記録を続けてみましょう。
              </p>
              <Link to="/records/new" className="button-primary button-link">
                記録する
              </Link>
            </div>
          ) : (
            <>
              <div className="card chart-card">
                <h2>体調の一覧</h2>
                <ConditionHeatmap daily={stats.data.daily} />
              </div>
              <div className="card chart-card">
                <h2>体調推移</h2>
                <ConditionSmallCharts daily={stats.data.daily} />
              </div>
              <div className="card chart-card">
                <h2>睡眠と体調</h2>
                <SleepChart daily={stats.data.daily} />
              </div>
              <div className="card chart-card">
                <h2>症状の発生頻度</h2>
                <SymptomChart symptoms={stats.data.symptoms} />
              </div>
            </>
          )}
        </>
      )}
    </section>
  )
}
