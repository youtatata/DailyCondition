import { BackButton } from '../components/BackButton'

/** 利用上の注意・プライバシー。登録前にも読めるよう、ログインなしで表示する */
export function PrivacyPage() {
  return (
    <main className="auth-page privacy-page">
      <BackButton fallback="/" />
      <h1>利用上の注意・プライバシー</h1>

      <section className="card">
        <h2>このサービスについて</h2>
        <p>
          Daily Condition は、日々の体調を記録して振り返るための、個人開発のポートフォリオです。
          商用サービスではなく、継続的な提供やデータの保全は保証していません。
        </p>
        <p>
          <strong>医療的な診断や助言は行いません。</strong>
          強い症状や急な体調の変化がある場合は、医療機関に相談してください。
        </p>
      </section>

      <section className="card">
        <h2>保存する情報</h2>
        <ul>
          <li>メールアドレスと、ログインに必要な認証情報</li>
          <li>体調の記録（体調・疲労度・気分・睡眠・症状・メモ・記録日時）</li>
          <li>AI分析の結果</li>
        </ul>
        <p>
          データは外部のクラウドサービス（Supabase、Render、Vercel）を利用して保存・処理します。
          他の利用者からは見えませんが、<strong>開発者（管理者）はデータを閲覧できる立場</strong>
          にあります。知られたくない内容はメモに書かないでください。
        </p>
      </section>

      <section className="card">
        <h2>AI分析について</h2>
        <ul>
          <li>「同意して分析する」を押したときだけ、外部のAIサービス（Google Gemini）へ送信します。</li>
          <li>
            送信するのは、日別の集計値と症状の回数、それらを比較した結果（体調天気を含む）、
            前回の提案の種類です。
          </li>
          <li>メモ、症状の内容メモ、メールアドレス、ユーザーIDは送信しません。</li>
          <li>
            送信内容はサービス改善に利用され、AIサービスの担当者が内容を確認する場合があります。
          </li>
          <li>AIの文章は参考情報であり、正確さは保証されません。</li>
        </ul>
      </section>

      <section className="card">
        <h2>退会とデータの削除</h2>
        <p>
          設定画面から退会すると、アカウントと、記録・AI分析結果をすべて削除します。
          削除したデータは元に戻せません。
        </p>
        <p>パスワードを再設定する機能はありません。忘れた場合は開発者に連絡してください。</p>
      </section>
    </main>
  )
}
