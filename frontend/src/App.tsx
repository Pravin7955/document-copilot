import { useEffect, useState } from 'react'
import type { Session } from '@supabase/supabase-js'
import { AppShell } from '@/components/app-shell'
import { SignInForm } from '@/components/sign-in-form'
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

  return session ? <AppShell email={session.user.email ?? ''} /> : <SignInForm />
}

export default App
