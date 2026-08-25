import { Link, Outlet, useParams } from "react-router-dom";

/**
 * Client-altitude chrome. The persistent context bar carries the ambient Client and GST Period
 * selectors plus the data-freshness stamp — the single most important safety affordance in this
 * domain (UX_ARCHITECTURE_V1 §1). In P0 the selectors and stamp are non-functional placeholders;
 * only the back-to-Practice affordance is wired.
 */
export function ClientLayout() {
  const { clientId } = useParams();

  return (
    <div className="flex min-h-screen flex-col">
      <div className="flex flex-wrap items-center gap-4 border-b bg-muted/40 px-6 py-2 text-sm">
        <Link to="/" className="font-medium text-primary hover:underline">
          ◀ Practice
        </Link>
        <span className="text-muted-foreground">Client:</span>
        <span className="font-mono font-medium">{clientId ?? "—"}</span>
        <span className="text-muted-foreground">Period:</span>
        <span className="font-medium">—</span>
        <span className="ml-auto flex items-center gap-2 text-xs text-muted-foreground">
          Data as of —
          <span className="rounded bg-amber-100 px-1.5 py-0.5 text-amber-800">
            SIMULATED-MVP / imported by file
          </span>
        </span>
      </div>
      <main className="flex-1 p-6">
        <Outlet />
      </main>
    </div>
  );
}
