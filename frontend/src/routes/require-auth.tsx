import { Navigate, Outlet } from "react-router-dom";

import { useCurrentUser } from "@/hooks/use-auth";

/**
 * Gate for authenticated routes. While the session is being resolved we show a neutral
 * placeholder; a resolved `null` user means "not signed in" → redirect to /login; a transport
 * failure is surfaced rather than mistaken for signed-out.
 */
export function RequireAuth() {
  const { data: user, isPending, isError } = useCurrentUser();

  if (isPending) {
    return (
      <div className="grid min-h-screen place-items-center text-muted-foreground">
        Loading…
      </div>
    );
  }

  if (isError) {
    return (
      <div className="grid min-h-screen place-items-center text-destructive">
        Could not reach the server. Please try again.
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
}
