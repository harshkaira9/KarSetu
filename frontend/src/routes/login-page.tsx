import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { useCurrentUser, useLogin } from "@/hooks/use-auth";
import { ApiError } from "@/lib/api/client";

/**
 * Sign-in screen. Auth is in P0 scope, so this is a real, working form against the API — but it
 * carries no business logic. MFA-required accounts are acknowledged; the second-factor step is a
 * later phase.
 */
export function LoginPage() {
  const { data: user, isPending } = useCurrentUser();
  const login = useLogin();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  // Already signed in — don't show the form.
  if (!isPending && user) {
    return <Navigate to="/" replace />;
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    login.mutate(
      { email, password },
      {
        onSuccess: (result) => {
          if (!result.mfa_required) {
            navigate("/", { replace: true });
          }
        },
      },
    );
  };

  const errorMessage =
    login.error instanceof ApiError
      ? login.error.message
      : login.error
        ? "Something went wrong. Please try again."
        : null;
  const mfaRequired = login.data?.mfa_required ?? false;

  return (
    <div className="grid min-h-screen place-items-center bg-muted/30 p-4">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-sm space-y-4 rounded-lg border bg-card p-6 shadow-sm"
      >
        <div>
          <h1 className="text-xl font-semibold">Sign in to KarSetu</h1>
          <p className="text-sm text-muted-foreground">Use your practice account.</p>
        </div>

        <label className="block space-y-1">
          <span className="text-sm font-medium">Email</span>
          <input
            type="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            autoComplete="username"
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          />
        </label>

        <label className="block space-y-1">
          <span className="text-sm font-medium">Password</span>
          <input
            type="password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            className="w-full rounded-md border border-input bg-background px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          />
        </label>

        {mfaRequired && (
          <p className="text-sm text-amber-700">
            This account requires MFA. Second-factor entry arrives in a later phase.
          </p>
        )}
        {errorMessage && <p className="text-sm text-destructive">{errorMessage}</p>}

        <Button type="submit" className="w-full" disabled={login.isPending}>
          {login.isPending ? "Signing in…" : "Sign in"}
        </Button>
      </form>
    </div>
  );
}
