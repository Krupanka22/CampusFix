import { defineConfig } from "vite";
const backend = process.env.BACKEND_URL || "http://127.0.0.1:8000";
export default defineConfig({
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          charts: ["recharts"],
        },
      },
    },
  },
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    proxy: Object.fromEntries(
      ["/api", "/admin", "/static"].map((p) => [p, { target: backend }]),
    ),
  },
});
