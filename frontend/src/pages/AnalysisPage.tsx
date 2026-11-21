import { Link } from 'react-router'
import { useAnalysisStatus, useRunAnalysis, type Analysis } from '../features/analysis/api'
import { PayloadPreview } from '../features/analysis/PayloadPreview'
import { formatDate, formatShortDate, formatTime } from '../lib/datetime'

const MIN_RECORDED_DAYS = 3

function AnalysisResult({ analysis }: { analysis: Analysis }) {
  return (
    <div className="card analysis-result">
      <h2>最新の分析結果</h2>
      <p className="status-text">
        {formatDate(analysis.period_end)} {formatTime(analysis.created_at)} 実行（対象：
        {formatShortDate(analysis.period_start)}〜{formatShortDate(analysis.period_end)}）
      </p>
      <p>{analysis.summary}</p>
      <h3>気づき</h3>
      <ul>
        {analysis.findings.map((finding) => (
          <li key={finding}>{finding}</li>
        ))}
      </ul>
      <h3>来週に向けて</h3>
      <p>{analysis.suggestion}</p>
    </div>
  )
}

/** S08 AI分析。送信内容を確認して同意したときだけ実行する（1日1回） */
export function AnalysisPage() {
  const status = useAnalysisStatus()
  const runAnalysis = useRunAnalysis()
  const data = status.data

  return (
    <section className="page">
      <h1>AI分析</h1>
      <p className="notice">
        AI分析は振り返りのための参考情報であり、医療的な判断ではありません。
        強い症状や急な体調の変化がある場合は医療機関に相談してください。
      </p>

      {status.isPending && <p className="status-text">読み込み中…</p>}
      {status.isError && <p className="error-text">{status.error.message}</p>}
      {data?.latest && <AnalysisResult analysis={data.latest} />}

      {data?.reason === 'ALREADY_RUN_TODAY' && (
        <p className="status-text">今日のAI分析は実行済みです。明日また実行できます。</p>
      )}
      {data?.reason === 'INSUFFICIENT_DATA' && (
        <div className="card today-status">
          <p>
            AI分析には、直近7日間で{MIN_RECORDED_DAYS}日以上の記録が必要です（現在
            {data.recorded_days}日）。
          </p>
          <Link to="/records/new" className="button-primary button-link">
            記録する
          </Link>
        </div>
      )}

      {data?.can_run && data.payload_preview && (
        <div className="card analysis-consent">
          <h2>AIへ送信する内容</h2>
          <PayloadPreview
            current={data.payload_preview.current_period}
            previous={data.payload_preview.previous_period}
          />
          <div className="notice">
            <ul>
              <li>上の集計値だけを外部のAIサービス（Google Gemini）へ送信します。</li>
              <li>メモ、症状の内容メモ、メールアドレスは送信しません。</li>
              <li>
                送信内容はサービス改善に利用され、AIサービスの担当者が内容を確認する場合があります。
              </li>
            </ul>
          </div>
          {/* 押した場所のすぐ近くで気づけるよう、ボタンの直前に表示する */}
          {runAnalysis.isError && (
            <p className="error-text" role="alert">
              {runAnalysis.error.message}
            </p>
          )}
          <button
            type="button"
            className="button-primary"
            onClick={() => runAnalysis.mutate()}
            disabled={runAnalysis.isPending}
          >
            {runAnalysis.isPending ? '分析中…（最大30秒）' : '同意して分析する'}
          </button>
        </div>
      )}
    </section>
  )
}
