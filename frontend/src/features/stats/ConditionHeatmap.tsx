import { useState } from 'react'
import { formatDate, formatShortDate } from '../../lib/datetime'
import {
  FATIGUE_OPTIONS,
  labelOf,
  MOOD_OPTIONS,
  OVERALL_OPTIONS,
  type Option,
} from '../records/options'
import type { DailyStat } from './api'
import { formatValue, TILE_COLORS } from './chartTheme'

// 日付の文字が重ならないよう、表示する日付はこの数までに間引く
const MAX_DATE_LABELS = 7

type Measure = {
  key: 'overall_avg' | 'fatigue_avg' | 'mood_avg'
  name: string
  options: Option<number>[]
  /** 色の段階（1=つらい 〜 5=良い）に変換する */
  toLevel: (value: number) => number
}

const MEASURES: Measure[] = [
  {
    key: 'overall_avg',
    name: '総合',
    options: OVERALL_OPTIONS,
    // 3段階を5段階に広げる（1→1、2→3、3→5）
    toLevel: (value) => (value - 1) * 2 + 1,
  },
  {
    key: 'fatigue_avg',
    name: '疲労度',
    options: FATIGUE_OPTIONS,
    // 疲労度は数値が大きいほどつらいため、向きをそろえる
    toLevel: (value) => TILE_COLORS.length + 1 - value,
  },
  { key: 'mood_avg', name: '気分', options: MOOD_OPTIONS, toLevel: (value) => value },
]

/** 記録のない日は undefined（色を塗らない） */
function tileColor(measure: Measure, day: DailyStat): string | undefined {
  const value = day[measure.key]
  return value == null ? undefined : TILE_COLORS[Math.round(measure.toLevel(value)) - 1]
}

/** 例：疲労度 強い。平均が整数でないときは、疲労度 3.5 */
function measureText(measure: Measure, day: DailyStat): string {
  const value = day[measure.key]
  return `${measure.name} ${labelOf(measure.options, value) || formatValue(value)}`
}

function dayText(day: DailyStat): string {
  if (day.record_count === 0) return `${formatDate(day.date)}：記録なし`
  return `${formatDate(day.date)}：${MEASURES.map((measure) => measureText(measure, day)).join('　')}`
}

/** 体調の一覧。総合・疲労度・気分を、日ごとの色のマス目で表示する */
export function ConditionHeatmap({ daily }: { daily: DailyStat[] }) {
  const [selectedDate, setSelectedDate] = useState<string | null>(null)
  const selected = daily.find((day) => day.date === selectedDate)
  const labelStep = Math.ceil(daily.length / MAX_DATE_LABELS)

  return (
    <>
      <div className="heatmap">
        <div className="heatmap-names" aria-hidden="true">
          {MEASURES.map((measure) => (
            <span key={measure.key}>{measure.name}</span>
          ))}
        </div>
        <div className="heatmap-days">
          {daily.map((day, index) => (
            <button
              key={day.date}
              type="button"
              className={`heatmap-day${day.date === selectedDate ? ' is-selected' : ''}`}
              aria-label={dayText(day)}
              title={dayText(day)}
              onClick={() => setSelectedDate(day.date)}
            >
              {MEASURES.map((measure) => {
                const color = tileColor(measure, day)
                return (
                  <span
                    key={measure.key}
                    className={`heatmap-tile${color ? '' : ' is-empty'}`}
                    style={{ background: color }}
                  />
                )
              })}
              <span className="heatmap-date">
                {index % labelStep === 0 && formatShortDate(day.date)}
              </span>
            </button>
          ))}
        </div>
      </div>
      <p className="heatmap-legend">
        つらい
        {TILE_COLORS.map((color) => (
          <span key={color} className="legend-swatch" style={{ background: color }} />
        ))}
        良い
        <span className="legend-swatch heatmap-legend-empty" />
        記録なし
      </p>
      <p className="status-text heatmap-detail" aria-live="polite">
        {selected ? dayText(selected) : 'マスを押すと、その日の内容を表示します'}
      </p>
    </>
  )
}
