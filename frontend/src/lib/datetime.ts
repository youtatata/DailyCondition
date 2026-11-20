/**
 * 日付・時刻の扱い。「日」の判定は日本時間で行う（企画書 7-2）。
 * 端末のタイムゾーン設定に左右されないよう、常に Asia/Tokyo を指定して変換する。
 */

const TIME_ZONE = 'Asia/Tokyo'
const JST_OFFSET = '+09:00'
const WEEKDAYS = ['日', '月', '火', '水', '木', '金', '土'] as const

// en-CA は "YYYY-MM-DD"、sv-SE は "YYYY-MM-DD HH:mm" の形式で出力される
const dateFormat = new Intl.DateTimeFormat('en-CA', { timeZone: TIME_ZONE })
const dateTimeFormat = new Intl.DateTimeFormat('sv-SE', {
  timeZone: TIME_ZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
})
const timeFormat = new Intl.DateTimeFormat('ja-JP', {
  timeZone: TIME_ZONE,
  hour: '2-digit',
  minute: '2-digit',
})

/** 今日の日付（日本時間、YYYY-MM-DD） */
export function todayJst(): string {
  return dateFormat.format(new Date())
}

const MONTHS_PER_YEAR = 12
const MONTH_PATTERN = /^\d{4}-(0[1-9]|1[0-2])$/

/** 今月（日本時間、YYYY-MM） */
export function currentMonthJst(): string {
  return monthOf(todayJst())
}

/** 日付（YYYY-MM-DD）の月（YYYY-MM） */
export function monthOf(date: string): string {
  return date.slice(0, 'YYYY-MM'.length)
}

export function isValidMonth(value: string): boolean {
  return MONTH_PATTERN.test(value)
}

/** 月（YYYY-MM）を delta か月ずらす（例：shiftMonth('2026-01', -1) → '2025-12'） */
export function shiftMonth(month: string, delta: number): string {
  const [year, monthNumber] = month.split('-').map(Number)
  const index = year * MONTHS_PER_YEAR + (monthNumber - 1) + delta
  const newYear = Math.floor(index / MONTHS_PER_YEAR)
  const newMonth = (index % MONTHS_PER_YEAR) + 1
  return `${newYear}-${String(newMonth).padStart(2, '0')}`
}

/** 月の表示（例：2026年11月） */
export function formatMonth(month: string): string {
  const [year, monthNumber] = month.split('-').map(Number)
  return `${year}年${monthNumber}月`
}

/** 日時を <input type="datetime-local"> の値（日本時間の YYYY-MM-DDTHH:mm）に変換する */
export function toDateTimeInputValue(value: Date | string = new Date()): string {
  return dateTimeFormat.format(new Date(value)).replace(' ', 'T')
}

/** <input type="datetime-local"> の値を、API に送る日時（+09:00 付き）に変換する */
export function fromDateTimeInputValue(value: string): string {
  return `${value}:00${JST_OFFSET}`
}

/** <input type="datetime-local"> の値から日付（YYYY-MM-DD）を取り出す */
export function dateOfDateTimeInputValue(value: string): string {
  return value.slice(0, 'YYYY-MM-DD'.length)
}

/** 時刻の表示（例：08:30） */
export function formatTime(value: string): string {
  return timeFormat.format(new Date(value))
}

/** グラフの目盛り用の短い日付表示（例：11/20） */
export function formatShortDate(date: string): string {
  const [, month, day] = date.split('-').map(Number)
  return `${month}/${day}`
}

/** 日付の表示（例：11月20日（金）） */
export function formatDate(date: string): string {
  const [year, month, day] = date.split('-').map(Number)
  const weekday = WEEKDAYS[new Date(year, month - 1, day).getDay()]
  return `${month}月${day}日（${weekday}）`
}
