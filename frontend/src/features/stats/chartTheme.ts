/**
 * グラフの色・大きさ。Recharts は SVG の属性で色を指定するため、CSS 変数ではなく値で持つ
 * （index.css の配色に合わせている）。
 */
export const CHART_COLORS = {
  overall: '#2f8f83',
  fatigue: '#d9822b',
  mood: '#3b7dd8',
  // 睡眠と体調の棒の色（その日の体調）
  good: '#3b7dd8',
  normal: '#c3cbd4',
  bad: '#e07a5f',
  // 「良い」の緑と区別するため、他のグラフで使っていない紫系にする
  symptom: '#8a6fbf',
  grid: '#e4e7eb',
  // 棒グラフで、押した・合わせた位置に出す背景（灰色の棒と区別できるよう薄くする）
  cursor: '#f1f3f5',
  text: '#616e7c',
} as const

/** マス目の色（つらい → 良い）。つらい日を強調しすぎないよう、オレンジは淡くする */
export const TILE_COLORS = [
  '#e9957d',
  '#f5cbbd',
  CHART_COLORS.normal,
  '#a3c3ee',
  CHART_COLORS.good,
] as const

export const CHART_HEIGHT = 240
export const AXIS_WIDTH = 32
export const AXIS_FONT_SIZE = 12
export const DOT_RADIUS = 3
export const LINE_WIDTH = 2

/** 期間が長いときは日付の目盛りを間引く（30日分を全部表示すると重なるため） */
export const X_AXIS_MIN_TICK_GAP = 16

export const NO_VALUE = '—'

/** ツールチップの値の表示（記録がない日は「—」） */
export function formatValue(value: unknown): string {
  return typeof value === 'number' ? String(value) : NO_VALUE
}
