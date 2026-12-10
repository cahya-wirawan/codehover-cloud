/// <reference types="vitest/config" />
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Only VITE_API_BASE is read by the app (scripts/check-env-usage.mjs enforces the allowlist).
// Provider secrets live on the server and never enter the bundle (08, 22).
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: { "/api": { target: "http://127.0.0.1:8000", changeOrigin: false } },
  },
  // site.html: the reading view for custom domains (T25), which the edge serves there instead of index.html.
  build: { sourcemap: false, target: "es2022", rollupOptions: { input: { main: "index.html", site: "site.html" } } },
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"], // e2e/ belongs to Playwright
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    restoreMocks: true,
    testTimeout: 15_000, // router-driven viewer tests run close to 5 s when every file runs at once
  },
});
