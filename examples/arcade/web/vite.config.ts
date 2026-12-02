import { defineConfig } from "vite";

// `npm run dev` proxies /api to a gateway on localhost:8080 (e.g. the compose stack's).
export default defineConfig({
  server: { proxy: { "/api": "http://localhost:8080" } },
});
