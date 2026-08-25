# KarSetu Frontend

React + TypeScript single-page app for the KarSetu practice/client workspace. This is the **P0 skeleton**: the two-altitude shell, cookie-session auth wiring, and the canonical money renderer. Business screens (triage worklist, the five-question client dashboard, reconciliation, reports) arrive in later phases.

## Stack

- **Vite** + **React 18** + **TypeScript** (strict).
- **Tailwind CSS** with shadcn/ui token conventions; **Radix** primitives.
- **React Router** for client-side routing.
- **TanStack Query** for server state; **React Hook Form** + **Zod** for forms and payload validation.
- **Vitest** + **Testing Library** for tests.

Money is **integer paise** end to end and is formatted only at the render boundary — see `src/lib/money.ts` and the `MoneyValue` component. Never store or compute money as a float.

## Prerequisites

- Node 20+ and npm.
- The backend API reachable at the base URL in `VITE_API_BASE_URL` (see below). Auth uses **HTTP-only session cookies**, so requests are sent with `credentials: "include"`; the API must allow the frontend origin via CORS with credentials.

## Setup

```bash
cp .env.example .env    # then adjust VITE_API_BASE_URL if needed
npm install
```

`VITE_API_BASE_URL` defaults to `http://localhost:8000/v1` and must include the `/v1` prefix. If unset at build time the client falls back to a same-origin `/v1` (useful behind a reverse proxy).

## Scripts

| Command            | What it does                                         |
| ------------------ | ---------------------------------------------------- |
| `npm run dev`      | Start the Vite dev server on port 5173.              |
| `npm run build`    | Type-check the project (`tsc -b`) then build.        |
| `npm run preview`  | Serve the production build locally.                  |
| `npm run typecheck`| Strict type-check with no emit.                      |
| `npm run lint`     | ESLint (flat config).                                |
| `npm run test`     | Run the Vitest suite once.                           |

CI runs install → lint → typecheck → build → test.

## Project layout

```
src/
  components/
    ui/            shadcn/Radix primitives (button, tooltip)
    money-value.tsx  canonical money renderer (paise-exact, tooltip shows raw paise)
  hooks/
    use-auth.ts    TanStack Query hooks: current user, login, logout
  lib/
    api/           fetch client (problem+json aware) and the auth API surface
    money.ts       formatPaise — the one place paise become a display string
    config.ts      API base URL
    utils.ts       cn() class merge
  providers/
    query-client.ts  configured QueryClient
  routes/
    require-auth.tsx     gate for authenticated routes
    practice-layout.tsx  practice altitude shell (left rail)
    client-layout.tsx    client altitude shell (context bar)
    *-page.tsx           screen compositions (P0 placeholders)
    router.tsx           route table
  test/            Vitest setup + money/MoneyValue tests
  main.tsx         app entry
```

## Routing (two-altitude shell)

- `/login` — public.
- `/` — **practice altitude**: Practice Cockpit (portfolio/triage).
- `/clients/:clientId` — **client altitude**: Client Dashboard, with the ambient client + GST period context bar.

Everything except `/login` sits behind `RequireAuth`, which redirects unauthenticated users to the login screen.

## Conventions

- Import from the `@/` alias (maps to `src/`), not long relative paths.
- Render money only through `MoneyValue` / `formatPaise`; pass raw integer paise as `number` or `bigint`.
- API payloads are snake_case and validated with Zod at the client boundary; components consume the parsed camel-friendly shapes.
