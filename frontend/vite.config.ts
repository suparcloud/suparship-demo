import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    // Local dev: the api runs on :8000 (docker-compose or uvicorn).
    proxy: { "/api": "http://localhost:8000" },
  },
});
