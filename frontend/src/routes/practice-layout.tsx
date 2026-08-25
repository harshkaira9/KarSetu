import { Link, Outlet, useNavigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { useCurrentUser, useLogout } from "@/hooks/use-auth";

/**
 * Primary sections of the left rail. Only the Practice Cockpit is wired in P0; the rest are
 * deliberate, visible placeholders so the information architecture is legible without implying
 * screens exist yet (UX_ARCHITECTURE_V1 §1 navigation model).
 */
const NAV_SECTIONS: { label: string; to: string; enabled: boolean }[] = [
  { label: "Practice Cockpit", to: "/", enabled: true },
  { label: "Clients", to: "#", enabled: false },
  { label: "Action Center", to: "#", enabled: false },
  { label: "Reports", to: "#", enabled: false },
  { label: "Settings", to: "#", enabled: false },
];

/** Practice-altitude chrome: persistent left rail + a header carrying identity and sign-out. */
export function PracticeLayout() {
  const { data: user } = useCurrentUser();
  const logout = useLogout();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout.mutate(undefined, {
      onSuccess: () => navigate("/login", { replace: true }),
    });
  };

  return (
    <div className="grid min-h-screen grid-cols-[220px_1fr]">
      <aside className="border-r bg-muted/30 p-4">
        <div className="mb-6 text-lg font-semibold">KarSetu</div>
        <nav className="space-y-1">
          {NAV_SECTIONS.map((section) =>
            section.enabled ? (
              <Link
                key={section.label}
                to={section.to}
                className="block rounded-md px-3 py-2 text-sm hover:bg-accent"
              >
                {section.label}
              </Link>
            ) : (
              <span
                key={section.label}
                title="Coming in a later phase"
                className="block cursor-not-allowed rounded-md px-3 py-2 text-sm text-muted-foreground/60"
              >
                {section.label}
              </span>
            ),
          )}
        </nav>
      </aside>

      <div className="flex min-h-screen flex-col">
        <header className="flex items-center justify-between border-b px-6 py-3">
          <span className="text-sm text-muted-foreground">Practice altitude</span>
          <div className="flex items-center gap-3">
            <span className="text-sm">{user?.email}</span>
            <Button
              variant="outline"
              size="sm"
              onClick={handleLogout}
              disabled={logout.isPending}
            >
              {logout.isPending ? "Signing out…" : "Sign out"}
            </Button>
          </div>
        </header>
        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
