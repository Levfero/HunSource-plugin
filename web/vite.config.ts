import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// `npm run dev` shows the pages with live reload, and takes the data from a running server.
const server = "http://127.0.0.1:7070";

export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/web": server, "/api": server } },
  test: { environment: "jsdom" },
});
