import type { Option } from '../features/records/options'

type Props<T> = {
  label: string
  options: Option<T>[]
  value: T | null
  onChange: (value: T | null) => void
  /** true の場合、選択中のボタンをもう一度押すと選択を解除できる（任意項目用） */
  clearable?: boolean
  required?: boolean
  error?: string
}

/** 段階評価などを、横に並んだボタンから1つ選ぶ部品（片手で押しやすいよう大きめのボタンにする） */
export function ChoiceGroup<T>({
  label,
  options,
  value,
  onChange,
  clearable = false,
  required = false,
  error,
}: Props<T>) {
  function handleClick(optionValue: T) {
    onChange(clearable && optionValue === value ? null : optionValue)
  }

  return (
    <fieldset className="choice-group">
      <legend>
        {label}
        {required && <span className="required-mark">必須</span>}
      </legend>
      <div className="choice-buttons">
        {options.map((option) => (
          <button
            key={String(option.value)}
            type="button"
            className="choice-button"
            aria-pressed={option.value === value}
            onClick={() => handleClick(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
      {error && <p className="field-error">{error}</p>}
    </fieldset>
  )
}
