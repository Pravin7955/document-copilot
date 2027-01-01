import { useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import type { Session } from '@supabase/supabase-js'
import { AppShell } from '@/components/app-shell'
import { RequireAuth } from '@/components/require-auth'
import { SignInForm } from '@/components/sign-in-form'
import { SignUpForm } from '@/components/sign-up-form'
import { supabase } from '@/lib/supabase'

function App() {
  const [session, setSession] = useState<Session | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    let isMounted = true
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      setSession(nextSession)
      setIsLoading(false)
    })

    void supabase.auth.getSession().then(({ data, error }) => {
      if (!isMounted) return
      if (error) console.error('Unable to restore the Supabase session.', error)
      setSession(data.session)
      setIsLoading(false)
    })

    return () => {
      isMounted = false
      subscription.unsubscribe()
    }
  }, [])

  if (isLoading) {
    return (
      <main className="grid min-h-svh place-items-center bg-background text-sm text-muted-foreground">
        Loading your workspace…
      </main>
    )
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/login"
          element={
            session ? (
              <Navigate to="/" replace />
            ) : (
              <SignInForm onAuthenticated={setSession} />
            )
          }
        />
        <Route
          path="/signup"
          element={
            session ? (
              <Navigate to="/" replace />
            ) : (
              <SignUpForm onAuthenticated={setSession} />
            )
          }
        />
        <Route element={<RequireAuth session={session} />}>
          <Route path="/" element={<AppShell email={session?.user.email ?? ''} />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
