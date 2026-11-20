import { useState, type FormEvent } from 'react'
import { ChoiceGroup } from '../../components/ChoiceGroup'
import { ApiError } from '../../lib/apiClient'
import { toDateTimeInputValue } from '../../lib/datetime'
import type { RecordInput, Symptom } from './api'
import { toRecordInput, validateForm, type FormErrors, type FormState } from './formState'
import {
  FATIGUE_OPTIONS,
  MAX_NOTE_LENGTH,
  MOOD_OPTIONS,
  OVERALL_OPTIONS,
  SLEEP_HOURS_OPTIONS,
  SLEEP_QUALITY_OPTIONS,
} from './options'
import { SymptomPicker } from './SymptomPicker'

type Props = {
  initialState: FormState
  symptoms: Symptom[]
  /** 睡眠の項目を最初から開いておくか（その日の最初の記録のときだけ開く。企画書 3-2） */
  sleepOpenByDefault: boolean
  submitLabel: string
  isSubmitting: boolean
  submitError: Error | null
  onSubmit: (input: RecordInput) => void
}

const NOT_SELECTED = ''

/** S04 の入力フォーム（作成・編集で共通）。入力順は企画書 3-2 のとおり */
export function RecordForm({
  initialState,
  symptoms,
  sleepOpenByDefault,
  submitLabel,
  isSubmitting,
  submitError,
  onSubmit,
}: Props) {
  const [state, setState] = useState(initialState)
  const [errors, setErrors] = useState<FormErrors>({})

  function update(patch: Partial<FormState>) {
    setState((current) => ({ ...current, ...patch }))
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const newErrors = validateForm(state, symptoms)
    setErrors(newErrors)
    if (Object.keys(newErrors).length > 0) return
    onSubmit(toRecordInput(state))
  }

  const hasErrors = Object.keys(errors).length > 0

  return (
    <form className="form" onSubmit={handleSubmit} noValidate>
      <label className="field">
        記録日時
        <input
          type="datetime-local"
          value={state.recordedAt}
          max={toDateTimeInputValue()}
          onChange={(e) => update({ recordedAt: e.target.value })}
        />
        {errors.recordedAt && <span className="field-error">{errors.recordedAt}</span>}
      </label>

      <ChoiceGroup
        label="総合的な体調"
        options={OVERALL_OPTIONS}
        value={state.overall}
        onChange={(overall) => update({ overall })}
        required
        error={errors.overall}
      />
      <ChoiceGroup
        label="疲労度"
        options={FATIGUE_OPTIONS}
        value={state.fatigue}
        onChange={(fatigue) => update({ fatigue })}
        required
        error={errors.fatigue}
      />
      <ChoiceGroup
        label="気分"
        options={MOOD_OPTIONS}
        value={state.mood}
        onChange={(mood) => update({ mood })}
        required
        error={errors.mood}
      />

      <details className="sleep-section" open={sleepOpenByDefault}>
        <summary>睡眠（1日1回の入力でOK）</summary>
        <label className="field">
          睡眠時間
          <select
            value={state.sleepHours ?? NOT_SELECTED}
            onChange={(e) =>
              update({
                sleepHours: e.target.value === NOT_SELECTED ? null : Number(e.target.value),
              })
            }
          >
            <option value={NOT_SELECTED}>未入力</option>
            {SLEEP_HOURS_OPTIONS.map((hours) => (
              <option key={hours} value={hours}>
                {hours}時間
              </option>
            ))}
          </select>
        </label>
        <ChoiceGroup
          label="睡眠の満足度"
          options={SLEEP_QUALITY_OPTIONS}
          value={state.sleepQuality}
          onChange={(sleepQuality) => update({ sleepQuality })}
          clearable
        />
      </details>

      <SymptomPicker
        symptoms={symptoms}
        value={state.symptoms}
        onChange={(value) => update({ symptoms: value })}
        errors={errors}
      />

      <label className="field">
        メモ（自由記述）
        <textarea
          rows={3}
          maxLength={MAX_NOTE_LENGTH}
          value={state.note}
          onChange={(e) => update({ note: e.target.value })}
        />
        {errors.note && <span className="field-error">{errors.note}</span>}
      </label>

      {hasErrors && <p className="error-text">入力内容を確認してください</p>}
      {submitError && <SubmitError error={submitError} />}
      <button type="submit" className="button-primary" disabled={isSubmitting}>
        {isSubmitting ? '保存中…' : submitLabel}
      </button>
    </form>
  )
}

function SubmitError({ error }: { error: Error }) {
  return (
    <div className="error-text">
      <p>{error.message}</p>
      {error instanceof ApiError && error.details.length > 0 && (
        <ul>
          {error.details.map((detail) => (
            <li key={`${detail.field}-${detail.message}`}>{detail.message}</li>
          ))}
        </ul>
      )}
    </div>
  )
}
