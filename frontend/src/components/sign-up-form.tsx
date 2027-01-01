import { useState, type FormEvent } from 'react'
import type { Session } from '@supabase/supabase-js'
import { Link, useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { supabase } from '@/lib/supabase'

interface SignUpFormProps {
  onAuthenticated: (session: Session) => void
}

export function SignUpForm({ onAuthenticated }: SignUpFormProps) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [needsEmailConfirmation, setNeedsEmailConfirmation] = useState(false)
  const navigate = useNavigate()

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setErrorMessage(null)
    setIsSubmitting(true)

    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: { emailRedirectTo: window.location.origin },
    })
    setIsSubmitting(false)

    if (error) {
      setErrorMessage(error.message)
    } else if (data.session) {
      onAuthenticated(data.session)
      navigate('/', { replace: true })
    } else {
      setNeedsEmailConfirmation(true)
    }
  }

  return (
    <main className="grid min-h-svh place-items-center bg-muted/40 px-4 py-10">
      <section className="w-full max-w-sm rounded-xl border bg-card p-7 text-card-foreground shadow-sm">
        <div className="mb-7">
          <p className="mb-2 text-sm font-semibold tracking-wide text-primary">DOCUMENT COPILOT</p>
          <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Sign up with your work email to get started.
          </p>
        </div>

        {needsEmailConfirmation ? (
          <div className="space-y-4" role="status">
            <p className="text-sm text-muted-foreground">
              Check your email for a confirmation link before signing in.
            </p>
            <Button asChild className="w-full" variant="outline">
              <Link to="/login">Return to sign in</Link>
            </Button>
          </div>
        ) : (
          <form className="space-y-4" onSubmit={handleSubmit}>
            <div className="space-y-2">
              <label className="text-sm font-medium" htmlFor="signup-email">Email</label>
              <input
                autoComplete="email"
                className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                id="signup-email"
                onChange={(event) => setEmail(event.target.value)}
                required
                type="email"
                value={email}
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium" htmlFor="signup-password">Password</label>
              <input
                autoComplete="new-password"
                className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                id="signup-password"
                onChange={(event) => setPassword(event.target.value)}
                required
                type="password"
                value={password}
              />
            </div>
            {errorMessage && <p className="text-sm text-destructive" role="alert">{errorMessage}</p>}
            <Button className="w-full" disabled={isSubmitting} size="lg" type="submit">
              {isSubmitting ? 'Creating account…' : 'Create account'}
            </Button>
          </form>
        )}

        {!needsEmailConfirmation && (
          <p className="mt-5 text-center text-sm text-muted-foreground">
            Already have an account?{' '}
            <Link className="font-medium text-primary underline-offset-4 hover:underline" to="/login">
              Sign in
            </Link>
          </p>
        )}
      </section>
    </main>
  )
}
