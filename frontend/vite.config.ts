import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    // The backend during development. The browser only ever talks to this server.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  // The code editor is a large chunk of its own, loaded only by the workspace.
  build: { chunkSizeWarningLimit: 3500 },
  test: { environment: "jsdom", setupFiles: "./src/test-setup.ts" },
});
