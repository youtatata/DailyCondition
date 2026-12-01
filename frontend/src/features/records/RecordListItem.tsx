import { Link } from 'react-router'
import { formatTime } from '../../lib/datetime'
import type { RecordData, Symptom } from './api'
import { FATIGUE_OPTIONS, labelOf, MOOD_OPTIONS, OVERALL_OPTIONS } from './options'

/** 一覧に表示する症状メモの最大文字数（超えた分は「…」で省略し、全文は詳細画面で見る） */
const NOTE_PREVIEW_LENGTH = 10

function previewNote(note: string): string {
  return note.length > NOTE_PREVIEW_LENGTH ? `${note.slice(0, NOTE_PREVIEW_LENGTH)}…` : note
}

type Props = {
  record: RecordData
  symptoms: Symptom[]
}

/** 記録一覧の1行。押すと記録詳細（S06）へ移動する */
export function RecordListItem({ record, symptoms }: Props) {
  // 例：頭痛・その他（吐いた）
  const symptomNames = record.symptoms
    .map((item) => {
      const name = symptoms.find((symptom) => symptom.id === item.symptom_id)?.name
      if (!name) return null
      return item.note ? `${name}（${previewNote(item.note)}）` : name
    })
    .filter(Boolean)
    .join('・')

  return (
    <li>
      <Link to={`/records/${record.id}`} className="record-item">
        <span className="record-time">{formatTime(record.recorded_at)}</span>
        <span className="record-body">
          <span>
            体調：<strong>{labelOf(OVERALL_OPTIONS, record.overall)}</strong>
            {' / '}疲労：{labelOf(FATIGUE_OPTIONS, record.fatigue)}
            {' / '}気分：{labelOf(MOOD_OPTIONS, record.mood)}
          </span>
          {record.sleep_hours != null && <span>睡眠：{record.sleep_hours}時間</span>}
          {symptomNames && <span className="record-symptoms">症状：{symptomNames}</span>}
        </span>
      </Link>
    </li>
  )
}
