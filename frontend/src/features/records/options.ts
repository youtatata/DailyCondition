/** 記録項目の選択肢（企画書 3-2）。value は API に送る値。 */

export type Option<T> = { value: T; label: string }

export const OVERALL_OPTIONS: Option<number>[] = [
  { value: 1, label: '悪い' },
  { value: 2, label: '普通' },
  { value: 3, label: '良い' },
]

/** 疲労度は「数値が大きいほど疲れている」 */
export const FATIGUE_OPTIONS: Option<number>[] = [
  { value: 1, label: 'ほぼない' },
  { value: 2, label: '少し' },
  { value: 3, label: 'ふつう' },
  { value: 4, label: '強い' },
  { value: 5, label: 'とても強い' },
]

export const MOOD_OPTIONS: Option<number>[] = [
  { value: 1, label: 'とても悪い' },
  { value: 2, label: '悪い' },
  { value: 3, label: 'ふつう' },
  { value: 4, label: '良い' },
  { value: 5, label: 'とても良い' },
]

export const SLEEP_QUALITY_OPTIONS: Option<number>[] = [
  { value: 1, label: 'とても不満' },
  { value: 2, label: '不満' },
  { value: 3, label: 'ふつう' },
  { value: 4, label: '満足' },
  { value: 5, label: 'とても満足' },
]

export const SEVERITY_OPTIONS: Option<number>[] = [
  { value: 1, label: '軽い' },
  { value: 2, label: '中程度' },
  { value: 3, label: '重い' },
]

export type Duration = 'short' | 'half_day' | 'all_day'

export const DURATION_OPTIONS: Option<Duration>[] = [
  { value: 'short', label: '数時間' },
  { value: 'half_day', label: '半日' },
  { value: 'all_day', label: 'ほぼ1日' },
]

const MAX_SLEEP_HOURS = 24
const SLEEP_HOURS_STEP = 0.5

/** 睡眠時間の選択肢（0〜24時間、0.5時間刻み） */
export const SLEEP_HOURS_OPTIONS: number[] = Array.from(
  { length: MAX_SLEEP_HOURS / SLEEP_HOURS_STEP + 1 },
  (_, index) => index * SLEEP_HOURS_STEP,
)

export const MAX_NOTE_LENGTH = 1000
export const MAX_SYMPTOM_NOTE_LENGTH = 100
export const DAILY_RECORD_LIMIT = 10

/** 値に対応するラベルを返す（見つからなければ空文字） */
export function labelOf<T>(options: Option<T>[], value: T | null | undefined): string {
  return options.find((option) => option.value === value)?.label ?? ''
}
