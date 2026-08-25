import { createBrowserRouter } from "react-router-dom";

import { ClientDashboardPage } from "@/routes/client-dashboard-page";
import { ClientLayout } from "@/routes/client-layout";
import { LoginPage } from "@/routes/login-page";
import { NotFoundPage } from "@/routes/not-found-page";
import { PracticeCockpitPage } from "@/routes/practice-cockpit-page";
import { PracticeLayout } from "@/routes/practice-layout";
import { RequireAuth } from "@/routes/require-auth";

/**
 * Two-altitude route shell (UX_ARCHITECTURE_V1 §1):
 *   /login                    public
 *   /                         practice altitude  → Practice Cockpit
 *   /clients/:clientId        client altitude    → Client Dashboard
 * Everything except /login sits behind RequireAuth.
 */
export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    element: <RequireAuth />,
    children: [
      {
        element: <PracticeLayout />,
        children: [{ path: "/", element: <PracticeCockpitPage /> }],
      },
      {
        element: <ClientLayout />,
        children: [{ path: "/clients/:clientId", element: <ClientDashboardPage /> }],
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
]);
