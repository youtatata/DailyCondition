import { Link } from 'react-router'
import { formatTime } from '../../lib/datetime'
import type { RecordData, Symptom } from './api'
import { FATIGUE_OPTIONS, labelOf, MOOD_OPTIONS, OVERALL_OPTIONS } from './options'

type Props = {
  record: RecordData
  symptoms: Symptom[]
}

/** 記録一覧の1行。押すと記録詳細（S06）へ移動する */
export function RecordListItem({ record, symptoms }: Props) {
  const symptomNames = record.symptoms
    .map((item) => symptoms.find((symptom) => symptom.id === item.symptom_id)?.name)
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
          {symptomNames && <span className="record-symptoms">症状：{symptomNames}</span>}
        </span>
      </Link>
    </li>
  )
}
