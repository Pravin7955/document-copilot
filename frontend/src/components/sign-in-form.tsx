import { useState, type FormEvent } from 'react'
import type { Session } from '@supabase/supabase-js'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { supabase } from '@/lib/supabase'

interface SignInFormProps {
  onAuthenticated: (session: Session) => void
}

interface RedirectState {
  from?: { pathname?: string }
}

export function SignInForm({ onAuthenticated }: SignInFormProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const location = useLocation()
  const navigate = useNavigate()
  const returnTo = (location.state as RedirectState | null)?.from?.pathname ?? '/'

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage(null)
    setIsSubmitting(true)

    const { data, error } = await supabase.auth.signInWithPassword({ email, password })
    setIsSubmitting(false)

    if (error) setErrorMessage(error.message)
    else if (data.session) {
      onAuthenticated(data.session)
      navigate(returnTo, { replace: true })
    }
  }

  return (
    <main className="grid min-h-svh place-items-center bg-muted/40 px-4 py-10">
      <section className="w-full max-w-sm rounded-xl border bg-card p-7 text-card-foreground shadow-sm">
        <div className="mb-7">
          <p className="mb-2 text-sm font-semibold tracking-wide text-primary">DOCUMENT COPILOT</p>
          <h1 className="text-2xl font-semibold tracking-tight">Sign in to your workspace</h1>
          <p className="mt-2 text-sm text-muted-foreground">Use your approved work account to continue.</p>
        </div>

        <form className="space-y-4" onSubmit={handleSubmit}>
          <div className="space-y-2">
            <label className="text-sm font-medium" htmlFor="email">Email</label>
            <input
              autoComplete="email"
              className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              id="email"
              onChange={(event) => setEmail(event.target.value)}
              required
              type="email"
              value={email}
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium" htmlFor="password">Password</label>
            <input
              autoComplete="current-password"
              className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              id="password"
              onChange={(event) => setPassword(event.target.value)}
              required
              type="password"
              value={password}
            />
          </div>
          {errorMessage && <p className="text-sm text-destructive" role="alert">{errorMessage}</p>}
          <Button className="w-full" disabled={isSubmitting} size="lg" type="submit">
            {isSubmitting ? 'Signing in…' : 'Sign in'}
          </Button>
        </form>
        <p className="mt-5 text-center text-sm text-muted-foreground">
          New to Document Copilot?{' '}
          <Link className="font-medium text-primary underline-offset-4 hover:underline" to="/signup">
            Create an account
          </Link>
        </p>
      </section>
    </main>
  )
}
