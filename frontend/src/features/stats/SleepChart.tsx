import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatDate, formatShortDate } from '../../lib/datetime'
import type { DailyStat } from './api'
import {
  AXIS_FONT_SIZE,
  AXIS_WIDTH,
  CHART_COLORS,
  CHART_HEIGHT,
  X_AXIS_MIN_TICK_GAP,
} from './chartTheme'

type OverallLevel = { label: string; color: string }

// 総合（日別平均）を3段階の色に分ける境目。1.5 未満は「悪い」、2.5 以上は「良い」
const BAD_BELOW = 1.5
const GOOD_FROM = 2.5

const LEVELS = {
  good: { label: '良い', color: CHART_COLORS.good },
  normal: { label: '普通', color: CHART_COLORS.normal },
  bad: { label: '悪い', color: CHART_COLORS.bad },
} satisfies Record<string, OverallLevel>

const LEGEND_ORDER = [LEVELS.bad, LEVELS.normal, LEVELS.good]

/** 記録のない日は棒も出ないため、値がない場合は「普通」として扱う */
function levelOf(overallAvg: number | null | undefined): OverallLevel {
  if (overallAvg == null) return LEVELS.normal
  if (overallAvg < BAD_BELOW) return LEVELS.bad
  if (overallAvg >= GOOD_FROM) return LEVELS.good
  return LEVELS.normal
}

function findDay(daily: DailyStat[], date: unknown): DailyStat | undefined {
  return daily.find((day) => day.date === date)
}

/**
 * 睡眠と体調。棒の高さが睡眠時間、棒の色がその日の総合的な体調。
 * 目盛りを1つ（時間）にして、体調の高さを睡眠時間と読み違えないようにしている。
 */
export function SleepChart({ daily }: { daily: DailyStat[] }) {
  return (
    <>
      <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
        <BarChart data={daily}>
          <CartesianGrid stroke={CHART_COLORS.grid} vertical={false} />
          <XAxis
            dataKey="date"
            tickFormatter={formatShortDate}
            minTickGap={X_AXIS_MIN_TICK_GAP}
            fontSize={AXIS_FONT_SIZE}
          />
          <YAxis
            domain={[0, 'auto']}
            allowDecimals={false}
            width={AXIS_WIDTH}
            fontSize={AXIS_FONT_SIZE}
            unit="h"
          />
          <Tooltip
            cursor={{ fill: CHART_COLORS.cursor }}
            labelFormatter={(label) => {
              const day = findDay(daily, label)
              return `${formatDate(String(label))}　体調：${levelOf(day?.overall_avg).label}`
            }}
            formatter={(value) => [`${String(value)}時間`, '睡眠時間']}
          />
          <Bar dataKey="sleep_hours" name="睡眠時間">
            {daily.map((day) => (
              <Cell key={day.date} fill={levelOf(day.overall_avg).color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <ul className="chart-legend" aria-label="棒の色（その日の体調）">
        {LEGEND_ORDER.map((level) => (
          <li key={level.label}>
            <span className="legend-swatch" style={{ background: level.color }} />
            {level.label}
          </li>
        ))}
      </ul>
    </>
  )
}
