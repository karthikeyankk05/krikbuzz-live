import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './contexts/AuthContext'
import { LiveProvider } from './contexts/LiveContext'
import AppLayout from './layouts/AppLayout'
import Admin from './pages/Admin'
import AuthPage from './pages/AuthPage'
import Landing from './pages/Landing'
import Live from './pages/Live'
import { AskPage, ChatPage, CommentaryPage, LeaderboardPage, PredictionsPage } from './pages/Simple'

export default function App() {
  const [client] = useState(() => new QueryClient({ defaultOptions: { queries: { retry: 1 } } }))
  return (
    <QueryClientProvider client={client}>
      <AuthProvider>
        <LiveProvider>
          <BrowserRouter>
            <Routes>
              <Route element={<AppLayout />}>
                <Route path="/" element={<Landing />} />
                <Route path="/login" element={<AuthPage mode="login" />} />
                <Route path="/signup" element={<AuthPage mode="signup" />} />
                <Route path="/live" element={<Live />} />
                <Route path="/commentary" element={<CommentaryPage />} />
                <Route path="/predictions" element={<PredictionsPage />} />
                <Route path="/leaderboard" element={<LeaderboardPage />} />
                <Route path="/chat" element={<ChatPage />} />
                <Route path="/ask" element={<AskPage />} />
                <Route path="/admin" element={<Admin />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Route>
            </Routes>
          </BrowserRouter>
        </LiveProvider>
      </AuthProvider>
    </QueryClientProvider>
  )
}
