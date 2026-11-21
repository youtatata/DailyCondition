import { NavLink, Outlet } from 'react-router'
import { ServerWakeNotice } from './ServerWakeNotice'

/** 画面下部のタブ。機能の追加に合わせて項目を増やす（企画書 4-2）。 */
const TABS = [
  { to: '/', label: 'ホーム' },
  { to: '/history', label: '履歴' },
  { to: '/stats', label: 'グラフ' },
  { to: '/analysis', label: 'AI' },
  { to: '/settings', label: '設定' },
] as const

/** ログイン後の画面の共通レイアウト */
export function AppLayout() {
  return (
    <div className="app-layout">
      <ServerWakeNotice />
      <main className="app-content">
        <Outlet />
      </main>
      <nav className="tab-bar" aria-label="メインメニュー">
        {TABS.map((tab) => (
          <NavLink key={tab.to} to={tab.to} end className="tab-item">
            {tab.label}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
