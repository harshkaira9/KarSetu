import { QueryClient } from "@tanstack/react-query";

/**
 * Single shared TanStack Query client (the frozen choice for server state — see
 * TECHNICAL_ARCHITECTURE_V1 §3.4). Conservative defaults for P0; the context-bar "reload"
 * affordance in later phases will drive explicit invalidation rather than aggressive refetching.
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
      refetchOnWindowFocus: false,
    },
  },
});
