import { createBrowserRouter, Navigate, RouterProvider } from 'react-router'
import { AppLayout } from './components/AppLayout'
import { GuestOnly, RequireAuth } from './features/auth/RequireAuth'
import { AnalysisPage } from './pages/AnalysisPage'
import { HistoryPage } from './pages/HistoryPage'
import { HomePage } from './pages/HomePage'
import { LoginPage } from './pages/LoginPage'
import { PrivacyPage } from './pages/PrivacyPage'
import { RecordDetailPage } from './pages/RecordDetailPage'
import { RecordEditPage } from './pages/RecordEditPage'
import { RecordNewPage } from './pages/RecordNewPage'
import { SettingsPage } from './pages/SettingsPage'
import { SignupPage } from './pages/SignupPage'

const router = createBrowserRouter([
  {
    path: '/login',
    element: (
      <GuestOnly>
        <LoginPage />
      </GuestOnly>
    ),
  },
  {
    path: '/signup',
    element: (
      <GuestOnly>
        <SignupPage />
      </GuestOnly>
    ),
  },
  { path: '/privacy', element: <PrivacyPage /> },
  {
    element: (
      <RequireAuth>
        <AppLayout />
      </RequireAuth>
    ),
    children: [
      { path: '/', element: <HomePage /> },
      { path: '/history', element: <HistoryPage /> },
      {
        path: '/stats',
        // グラフのライブラリは大きいため、グラフ画面を開いたときに読み込む
        lazy: async () => ({ Component: (await import('./pages/StatsPage')).StatsPage }),
      },
      { path: '/analysis', element: <AnalysisPage /> },
      { path: '/records/new', element: <RecordNewPage /> },
      { path: '/records/:id', element: <RecordDetailPage /> },
      { path: '/records/:id/edit', element: <RecordEditPage /> },
      { path: '/settings', element: <SettingsPage /> },
    ],
  },
  { path: '*', element: <Navigate to="/" replace /> },
])

function App() {
  return <RouterProvider router={router} />
}

export default App
