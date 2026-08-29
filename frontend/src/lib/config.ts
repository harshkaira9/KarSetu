/**
 * Runtime configuration for the SPA, resolved from Vite env vars at build time.
 *
 * `VITE_API_BASE_URL` includes the `/v1` prefix (see `.env.example`). In production the SPA is
 * served same-origin as the API, so the sensible fallback is the relative path `/v1`.
 */
export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? "/v1";
