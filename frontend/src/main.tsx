import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Component, StrictMode, useEffect, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Toaster } from 'sonner'
import { Shell } from './components/Shell'
import { Empty, Failed, Loading } from './components/ui'
import './index.css'
import { ApiError } from './lib/api'
import { useMe } from './lib/hooks'
import { ChildPage } from './pages/ChildPage'
import { ChildrenPage } from './pages/ChildrenPage'
import { InterviewPage } from './pages/InterviewPage'
import { LoginPage } from './pages/LoginPage'
import { MethodPage } from './pages/MethodPage'
import { OverviewPage } from './pages/OverviewPage'
import { ReportPage } from './pages/ReportPage'
import { ReportsPage } from './pages/ReportsPage'

const client = new QueryClient({
  mutationCache: new MutationCache({
    // Every change can affect the counts and lists on other pages.
    // After a delete, the record that is still on the screen must not be loaded again.
    onSuccess: (_data, _variables, _result, mutation) =>
      void client.invalidateQueries({
        predicate: ({ queryKey }) => queryKey[0] !== 'me' && !(mutation.meta?.deletes && queryKey[1] === 'one'),
      }),
  }),
  defaultOptions: {
    queries: { staleTime: 10_000, retry: (count, error) => count < 2 && !(error instanceof ApiError && error.status >= 400) },
  },
})

/** Shows a way out instead of an empty page if a component fails. */
class CrashScreen extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="p-8">
        <Failed error={new Error('This page stopped working. Saved answers are safe.')} retry={() => window.location.assign('/')} />
      </div>
    )
  }
}

function App() {
  const { data: me, isPending, error, refetch } = useMe()
  const location = useLocation()
  const navigate = useNavigate()
  useEffect(() => {
    const signedOut = () => {
      client.clear()
      navigate('/login', { state: { from: window.location.pathname } })
    }
    window.addEventListener('signed-out', signedOut)
    return () => window.removeEventListener('signed-out', signedOut)
  }, [navigate])
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [location.pathname])

  if (location.pathname === '/login') return <LoginPage />
  if (isPending) return <Loading />
  if (error instanceof ApiError && error.status === 401) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  if (!me) return <div className="p-8"><Failed error={error ?? new Error('Please reload the page')} retry={() => void refetch()} /></div>
  return (
    <Routes>
      <Route path="/interview/:id" element={<InterviewPage />} />
      <Route element={<Shell me={me} />}>
        <Route index element={<OverviewPage me={me} />} />
        <Route path="/children" element={<ChildrenPage />} />
        <Route path="/children/:id" element={<ChildPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/reports/:id" element={<ReportPage />} />
        <Route path="/method" element={<MethodPage />} />
        <Route path="*" element={<Empty title="This page does not exist" />} />
      </Route>
    </Routes>
  )
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <CrashScreen><BrowserRouter><App /></BrowserRouter></CrashScreen>
      <Toaster position="bottom-right" toastOptions={{ className: '!font-sans' }} />
    </QueryClientProvider>
  </StrictMode>,
)
