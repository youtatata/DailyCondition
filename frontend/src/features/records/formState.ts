/** 記録フォームの入力状態と、API の形式との変換・入力チェック。 */

import {
  dateOfDateTimeInputValue,
  fromDateTimeInputValue,
  toDateTimeInputValue,
} from '../../lib/datetime'
import type { RecordData, RecordInput, Symptom } from './api'
import { MAX_NOTE_LENGTH, MAX_SYMPTOM_NOTE_LENGTH, type Duration } from './options'

export type SymptomState = {
  severity: number | null
  duration: Duration | null
  note: string
}

export type FormState = {
  /** <input type="datetime-local"> の値（日本時間） */
  recordedAt: string
  overall: number | null
  fatigue: number | null
  mood: number | null
  sleepHours: number | null
  sleepQuality: number | null
  note: string
  /** 選択中の症状（キーは症状 ID） */
  symptoms: Record<number, SymptomState>
}

/** 入力エラー。キーは項目名（症状は "symptom.<ID>.severity" など） */
export type FormErrors = Record<string, string>

export const EMPTY_SYMPTOM: SymptomState = { severity: null, duration: null, note: '' }

/** 新規作成時の初期値（記録日時は現在時刻） */
export function emptyFormState(): FormState {
  return {
    recordedAt: toDateTimeInputValue(),
    overall: null,
    fatigue: null,
    mood: null,
    sleepHours: null,
    sleepQuality: null,
    note: '',
    symptoms: {},
  }
}

/** 既存の記録を編集するときの初期値 */
export function formStateFromRecord(record: RecordData): FormState {
  return {
    recordedAt: toDateTimeInputValue(record.recorded_at),
    overall: record.overall,
    fatigue: record.fatigue,
    mood: record.mood,
    sleepHours: record.sleep_hours ?? null,
    sleepQuality: record.sleep_quality ?? null,
    note: record.note ?? '',
    symptoms: Object.fromEntries(
      record.symptoms.map((symptom) => [
        symptom.symptom_id,
        {
          severity: symptom.severity,
          duration: symptom.duration ?? null,
          note: symptom.note ?? '',
        },
      ]),
    ),
  }
}

/** 入力チェック。サーバー側でも同じ内容を検証するが、送信前に分かりやすく表示するために行う */
export function validateForm(state: FormState, symptoms: Symptom[]): FormErrors {
  const errors: FormErrors = {}
  if (!state.recordedAt) {
    errors.recordedAt = '記録日時を入力してください'
  } else if (state.recordedAt > toDateTimeInputValue()) {
    errors.recordedAt = '未来の日時は指定できません'
  }
  if (state.overall === null) errors.overall = '選択してください'
  if (state.fatigue === null) errors.fatigue = '選択してください'
  if (state.mood === null) errors.mood = '選択してください'
  if (state.note.length > MAX_NOTE_LENGTH) {
    errors.note = `${MAX_NOTE_LENGTH}文字以内で入力してください`
  }
  for (const symptom of symptoms) {
    const selected = state.symptoms[symptom.id]
    if (!selected) continue
    if (selected.severity === null) {
      errors[`symptom.${symptom.id}.severity`] = '程度を選択してください'
    }
    if (symptom.requires_note && !selected.note.trim()) {
      errors[`symptom.${symptom.id}.note`] = '内容を入力してください'
    } else if (selected.note.length > MAX_SYMPTOM_NOTE_LENGTH) {
      errors[`symptom.${symptom.id}.note`] = `${MAX_SYMPTOM_NOTE_LENGTH}文字以内で入力してください`
    }
  }
  return errors
}

/** 入力チェック済みの状態を API の形式に変換する */
export function toRecordInput(state: FormState): RecordInput {
  return {
    recorded_at: fromDateTimeInputValue(state.recordedAt),
    overall: state.overall ?? 0,
    fatigue: state.fatigue ?? 0,
    mood: state.mood ?? 0,
    sleep_hours: state.sleepHours,
    sleep_quality: state.sleepQuality,
    note: state.note.trim() || null,
    symptoms: Object.entries(state.symptoms).map(([id, symptom]) => ({
      symptom_id: Number(id),
      severity: symptom.severity ?? 0,
      duration: symptom.duration,
      note: symptom.note.trim() || null,
    })),
  }
}

export function recordDateOf(state: FormState): string {
  return dateOfDateTimeInputValue(state.recordedAt)
}
