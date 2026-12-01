import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatDate, formatShortDate } from '../../lib/datetime'
import { labelOf, OVERALL_OPTIONS } from '../records/options'
import type { DailyStat } from './api'
import {
  AXIS_FONT_SIZE,
  CHART_COLORS,
  DOT_RADIUS,
  formatValue,
  LINE_WIDTH,
  X_AXIS_MIN_TICK_GAP,
} from './chartTheme'

const PLOT_HEIGHT = 96
const DATE_AXIS_HEIGHT = 28
// 3つのグラフの横位置をそろえるため、縦軸の幅を共通にする
const VALUE_AXIS_WIDTH = 40
// 上下の端の点が切れないようにする余白
const VALUE_AXIS_PADDING = { top: 8, bottom: 8 }
// 1つのグラフを押すと、3つとも同じ日の値を表示する
const SYNC_ID = 'condition'

type Measure = {
  key: 'overall_avg' | 'fatigue_avg' | 'mood_avg'
  name: string
  note?: string
  color: string
  ticks: number[]
  formatTick?: (value: number) => string
}

const MEASURES: Measure[] = [
  {
    key: 'overall_avg',
    name: '総合',
    color: CHART_COLORS.overall,
    ticks: [1, 2, 3],
    formatTick: (value) => labelOf(OVERALL_OPTIONS, value),
  },
  {
    key: 'fatigue_avg',
    name: '疲労度',
    note: '上にあるほど、疲れが強い',
    color: CHART_COLORS.fatigue,
    ticks: [1, 3, 5],
  },
  {
    key: 'mood_avg',
    name: '気分',
    note: '上にあるほど、気分が良い',
    color: CHART_COLORS.mood,
    ticks: [1, 3, 5],
  },
]

type Props = { daily: DailyStat[]; measure: Measure; showDates: boolean }

function MeasureChart({ daily, measure, showDates }: Props) {
  const { ticks } = measure
  const formatTick = (value: number) => measure.formatTick?.(value) || formatValue(value)

  return (
    <section className="measure-chart">
      <h3>
        <span className="legend-swatch" style={{ background: measure.color }} />
        {measure.name}
        {measure.note && <small>{measure.note}</small>}
      </h3>
      <ResponsiveContainer width="100%" height={PLOT_HEIGHT + (showDates ? DATE_AXIS_HEIGHT : 0)}>
        <LineChart data={daily} syncId={SYNC_ID}>
          <CartesianGrid stroke={CHART_COLORS.grid} vertical={false} syncWithTicks />
          <XAxis
            dataKey="date"
            hide={!showDates}
            height={DATE_AXIS_HEIGHT}
            tickFormatter={formatShortDate}
            minTickGap={X_AXIS_MIN_TICK_GAP}
            fontSize={AXIS_FONT_SIZE}
          />
          <YAxis
            domain={[ticks[0], ticks[ticks.length - 1]]}
            ticks={ticks}
            interval={0}
            tickFormatter={formatTick}
            padding={VALUE_AXIS_PADDING}
            width={VALUE_AXIS_WIDTH}
            fontSize={AXIS_FONT_SIZE}
          />
          <Tooltip
            labelFormatter={(label) => formatDate(String(label))}
            formatter={(value) => formatTick(Number(value))}
          />
          <Line
            dataKey={measure.key}
            name={measure.name}
            stroke={measure.color}
            strokeWidth={LINE_WIDTH}
            dot={{ r: DOT_RADIUS }}
            connectNulls
          />
        </LineChart>
      </ResponsiveContainer>
    </section>
  )
}

/** 体調推移。総合・疲労度・気分を、日付をそろえた3つの折れ線で表示する */
export function ConditionSmallCharts({ daily }: { daily: DailyStat[] }) {
  return (
    <>
      {MEASURES.map((measure, index) => (
        <MeasureChart
          key={measure.key}
          daily={daily}
          measure={measure}
          showDates={index === MEASURES.length - 1}
        />
      ))}
    </>
  )
}
