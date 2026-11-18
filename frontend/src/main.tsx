import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import './index.css'
import App from './App.tsx'
import { ApiError } from './lib/apiClient'
import { AuthProvider } from './features/auth/AuthProvider'

const MAX_RETRY_COUNT = 2

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // 通信エラー・サーバーエラーのみ再試行する（4xx は再試行しても結果が変わらない）
      retry: (failureCount, error) =>
        failureCount < MAX_RETRY_COUNT && !(error instanceof ApiError && error.status < 500),
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </QueryClientProvider>
  </StrictMode>,
)
