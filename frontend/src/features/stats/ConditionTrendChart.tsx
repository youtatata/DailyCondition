import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatDate, formatShortDate } from '../../lib/datetime'
import type { DailyStat } from './api'
import {
  AXIS_FONT_SIZE,
  AXIS_WIDTH,
  CHART_COLORS,
  CHART_HEIGHT,
  DOT_RADIUS,
  formatValue,
  LINE_WIDTH,
  X_AXIS_MIN_TICK_GAP,
} from './chartTheme'

const FIVE_LEVELS = [1, 2, 3, 4, 5]
const OVERALL_KEY = 'overall_on_five_scale'

/**
 * 総合（3段階）を5段階の目盛りの位置に変換する（1→1、2→3、3→5）。
 * 疲労度・気分（5段階）と1つの目盛りで見られるようにするため。
 */
function toFiveScale(overall: number): number {
  return (overall - 1) * 2 + 1
}

type ChartRow = DailyStat & { [OVERALL_KEY]: number | null }

/** ツールチップでは、総合は変換前の値（3段階）を表示する */
function formatTooltip(value: unknown, _name: unknown, item: { dataKey?: unknown; payload?: ChartRow }) {
  if (item.dataKey === OVERALL_KEY) {
    const original = item.payload?.overall_avg
    return original == null ? formatValue(original) : `${original}（3段階）`
  }
  return formatValue(value)
}

/** 体調推移（折れ線）。記録のない日をまたいで、前後の記録を線でつなぐ */
export function ConditionTrendChart({ daily }: { daily: DailyStat[] }) {
  const data: ChartRow[] = daily.map((day) => ({
    ...day,
    [OVERALL_KEY]: day.overall_avg == null ? null : toFiveScale(day.overall_avg),
  }))

  return (
    <ResponsiveContainer width="100%" height={CHART_HEIGHT}>
      <LineChart data={data}>
        <CartesianGrid stroke={CHART_COLORS.grid} vertical={false} />
        <XAxis
          dataKey="date"
          tickFormatter={formatShortDate}
          minTickGap={X_AXIS_MIN_TICK_GAP}
          fontSize={AXIS_FONT_SIZE}
        />
        <YAxis domain={[1, 5]} ticks={FIVE_LEVELS} width={AXIS_WIDTH} fontSize={AXIS_FONT_SIZE} />
        <Tooltip labelFormatter={(label) => formatDate(String(label))} formatter={formatTooltip} />
        <Legend />
        <Line
          dataKey="fatigue_avg"
          name="疲労度"
          stroke={CHART_COLORS.fatigue}
          strokeWidth={LINE_WIDTH}
          dot={{ r: DOT_RADIUS }}
          connectNulls
        />
        <Line
          dataKey="mood_avg"
          name="気分"
          stroke={CHART_COLORS.mood}
          strokeWidth={LINE_WIDTH}
          dot={{ r: DOT_RADIUS }}
          connectNulls
        />
        {/* 総合は最後に描いて一番手前に表示する（同じ高さの点に隠れないように） */}
        <Line
          dataKey={OVERALL_KEY}
          name="総合"
          stroke={CHART_COLORS.overall}
          strokeWidth={LINE_WIDTH}
          dot={{ r: DOT_RADIUS }}
          connectNulls
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
