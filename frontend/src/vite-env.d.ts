/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL?: string
  readonly VITE_API_KEY?: string
}

declare module 'vite/client' {
  interface ImportMetaEnv {
    readonly VITE_API_URL?: string
    readonly VITE_API_KEY?: string
  }
}

