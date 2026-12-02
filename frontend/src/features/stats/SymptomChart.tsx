import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { SymptomCount } from './api'
import { AXIS_FONT_SIZE, CHART_COLORS } from './chartTheme'

// 症状の数に合わせてグラフの高さを変える
const ROW_HEIGHT = 40
const AXIS_HEIGHT = 32
const LABEL_WIDTH = 80

/** 症状の発生頻度（横棒）。件数の多い順に上から並べる */
export function SymptomChart({ symptoms }: { symptoms: SymptomCount[] }) {
  if (symptoms.length === 0) {
    return <p className="status-text">期間内に記録された症状はありません</p>
  }

  return (
    <ResponsiveContainer width="100%" height={symptoms.length * ROW_HEIGHT + AXIS_HEIGHT}>
      <BarChart data={symptoms} layout="vertical">
        <CartesianGrid stroke={CHART_COLORS.grid} horizontal={false} />
        <XAxis type="number" allowDecimals={false} fontSize={AXIS_FONT_SIZE} />
        <YAxis
          type="category"
          dataKey="name"
          width={LABEL_WIDTH}
          fontSize={AXIS_FONT_SIZE}
        />
        <Tooltip cursor={{ fill: CHART_COLORS.cursor }} />
        <Bar dataKey="count" name="記録回数" fill={CHART_COLORS.symptom} />
      </BarChart>
    </ResponsiveContainer>
  )
}
