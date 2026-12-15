import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// In development, /api requests are proxied to the FastAPI server so no CORS setup is needed.
export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    css: false,
  },
  server: {
    port: 5173,
    proxy: {
      "/api": { target: "http://127.0.0.1:8000", changeOrigin: true },
    },
  },
});
