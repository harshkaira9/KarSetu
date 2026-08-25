/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the KarSetu API, including the `/v1` prefix. See `.env.example`. */
  readonly VITE_API_BASE_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
