import { Button } from '@/components/ui/button'
import { supabase } from '@/lib/supabase'
import { Link } from 'react-router-dom'

interface AppShellProps {
  email: string
}

export function AppShell({ email }: AppShellProps) {
  async function handleSignOut() {
    const { error } = await supabase.auth.signOut()
    if (error) console.error('Unable to sign out.', error)
  }

  return (
    <div className="flex min-h-svh bg-background text-foreground">
      <aside className="hidden w-64 shrink-0 border-r bg-muted/20 p-5 sm:block">
        <Link className="text-sm font-semibold tracking-wide" to="/">DOCUMENT COPILOT</Link>
        <div className="mt-10 rounded-lg border bg-card px-3 py-2.5 text-sm font-medium">Research workspace</div>
      </aside>
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 items-center justify-between border-b px-5 sm:px-8">
          <span className="text-sm font-semibold tracking-wide sm:hidden">DOCUMENT COPILOT</span>
          <span className="ml-auto mr-4 hidden max-w-64 truncate text-sm text-muted-foreground sm:block">{email}</span>
          <Button onClick={handleSignOut} variant="outline">Sign out</Button>
        </header>
        <section className="mx-auto flex w-full max-w-4xl flex-1 flex-col px-5 py-12 sm:px-8">
          <p className="text-sm font-medium text-primary">Research workspace</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight">Welcome back</h1>
          <p className="mt-3 max-w-xl text-muted-foreground">
            Your document research tools will appear here. Sign in is connected and your workspace is ready.
          </p>
        </section>
      </main>
    </div>
  )
}
