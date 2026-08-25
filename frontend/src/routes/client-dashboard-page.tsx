import { useParams } from "react-router-dom";

/**
 * Client Dashboard — client altitude. P0 placeholder: the five-question dashboard
 * (UX_ARCHITECTURE_V1 §4) arrives in a later phase. The client is bound by the route param and
 * echoed by the context bar in ClientLayout.
 */
export function ClientDashboardPage() {
  const { clientId } = useParams();

  return (
    <div className="space-y-2">
      <h1 className="text-2xl font-semibold">Client Dashboard</h1>
      <p className="text-muted-foreground">
        Client <span className="font-mono">{clientId}</span> — P0 placeholder. The five-question
        dashboard arrives in a later phase.
      </p>
    </div>
  );
}
