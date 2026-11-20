import { ChoiceGroup } from '../../components/ChoiceGroup'
import type { Symptom } from './api'
import { EMPTY_SYMPTOM, type FormErrors, type SymptomState } from './formState'
import { DURATION_OPTIONS, MAX_SYMPTOM_NOTE_LENGTH, SEVERITY_OPTIONS } from './options'

type Props = {
  symptoms: Symptom[]
  value: Record<number, SymptomState>
  onChange: (value: Record<number, SymptomState>) => void
  errors: FormErrors
}

/** 症状の選択。選んだ症状ごとに程度・継続時間・内容メモを入力する（企画書 3-2） */
export function SymptomPicker({ symptoms, value, onChange, errors }: Props) {
  function toggle(id: number) {
    const next = { ...value }
    if (next[id]) {
      delete next[id]
    } else {
      next[id] = EMPTY_SYMPTOM
    }
    onChange(next)
  }

  function update(id: number, patch: Partial<SymptomState>) {
    onChange({ ...value, [id]: { ...value[id], ...patch } })
  }

  return (
    <fieldset className="choice-group">
      <legend>症状（あれば選択）</legend>
      <div className="choice-buttons wrap">
        {symptoms.map((symptom) => (
          <button
            key={symptom.id}
            type="button"
            className="choice-button"
            aria-pressed={Boolean(value[symptom.id])}
            onClick={() => toggle(symptom.id)}
          >
            {symptom.name}
          </button>
        ))}
      </div>

      {symptoms
        .filter((symptom) => value[symptom.id])
        .map((symptom) => {
          const selected = value[symptom.id]
          return (
            <div key={symptom.id} className="symptom-detail">
              <p className="symptom-name">{symptom.name}</p>
              <ChoiceGroup
                label="程度"
                options={SEVERITY_OPTIONS}
                value={selected.severity}
                onChange={(severity) => update(symptom.id, { severity })}
                required
                error={errors[`symptom.${symptom.id}.severity`]}
              />
              <ChoiceGroup
                label="継続時間"
                options={DURATION_OPTIONS}
                value={selected.duration}
                onChange={(duration) => update(symptom.id, { duration })}
                clearable
              />
              <label className="field">
                <span>
                  内容メモ
                  {symptom.requires_note && <span className="required-mark">必須</span>}
                </span>
                <input
                  type="text"
                  maxLength={MAX_SYMPTOM_NOTE_LENGTH}
                  value={selected.note}
                  onChange={(e) => update(symptom.id, { note: e.target.value })}
                  placeholder={symptom.requires_note ? '例：目の疲れ' : ''}
                />
                {errors[`symptom.${symptom.id}.note`] && (
                  <span className="field-error">{errors[`symptom.${symptom.id}.note`]}</span>
                )}
              </label>
            </div>
          )
        })}
    </fieldset>
  )
}
