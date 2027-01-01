import type { Session } from '@supabase/supabase-js'
import { Navigate, Outlet, useLocation } from 'react-router-dom'

interface RequireAuthProps {
  session: Session | null
}

export function RequireAuth({ session }: RequireAuthProps) {
  const location = useLocation()

  if (!session) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  return <Outlet />
}
