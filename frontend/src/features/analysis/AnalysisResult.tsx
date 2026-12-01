import { formatDate, formatShortDate, formatTime } from '../../lib/datetime'
import type { Analysis, Suggestion, Weather } from './api'
import { weatherLabel } from './weather'

const WEATHER_ICONS: Record<Weather['first'], string> = {
  晴れ: '☀️',
  曇り: '☁️',
  雨: '🌧️',
}

function WeatherHeadline({ weather, headline }: { weather: Weather | null; headline: string }) {
  const icons = weather && [...new Set([weather.first, weather.second])].map((kind) => WEATHER_ICONS[kind])

  return (
    <div className="weather">
      {weather && icons && (
        <>
          <p className="weather-icons" aria-hidden="true">
            {icons.join(' → ')}
          </p>
          <p className="weather-label">体調天気：{weatherLabel(weather)}</p>
        </>
      )}
      <p className="weather-headline">{headline}</p>
    </div>
  )
}

function SuggestionCard({ suggestion }: { suggestion: Suggestion }) {
  return (
    <li className="suggestion">
      <span className="suggestion-category">{suggestion.category}</span>
      <p className="suggestion-action">{suggestion.action}</p>
      <dl>
        <dt>いつ</dt>
        <dd>{suggestion.timing}</dd>
        <dt>根拠</dt>
        <dd>{suggestion.reason}</dd>
      </dl>
    </li>
  )
}

/** 最新の分析結果。以前の形式（見出しなし・提案1文）で保存された結果も表示する */
export function AnalysisResult({ analysis }: { analysis: Analysis }) {
  return (
    <div className="card analysis-result">
      <h2>最新の分析結果</h2>
      <p className="status-text">
        {formatDate(analysis.period_end)} {formatTime(analysis.created_at)} 実行（対象：
        {formatShortDate(analysis.period_start)}〜{formatShortDate(analysis.period_end)}）
      </p>
      {analysis.headline && (
        <WeatherHeadline weather={analysis.weather} headline={analysis.headline} />
      )}
      <p>{analysis.summary}</p>
      <h3>気づき</h3>
      <ul>
        {analysis.findings.map((finding) => (
          <li key={finding}>{finding}</li>
        ))}
      </ul>
      <h3>来週に向けて</h3>
      {analysis.suggestion && <p>{analysis.suggestion}</p>}
      {analysis.suggestions.length > 0 && (
        <ol className="suggestion-list">
          {analysis.suggestions.map((suggestion) => (
            <SuggestionCard key={suggestion.action} suggestion={suggestion} />
          ))}
        </ol>
      )}
    </div>
  )
}
