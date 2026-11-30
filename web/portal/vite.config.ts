import path from "node:path";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const THESIS_DIR = path.resolve(import.meta.dirname, "../../docs/thesis");
const GOVERNANCE_DIR = path.resolve(
  import.meta.dirname,
  "../../docs/governance",
);

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "src"),
      // El reporte se lee de docs/thesis/ al construir (sección /reporte).
      "@thesis": THESIS_DIR,
      // La gobernanza se lee de docs/governance/ al construir (sección /gobernanza).
      "@governance": GOVERNANCE_DIR,
    },
  },
  server: {
    proxy: { "/api": "http://localhost:8080" },
    fs: { allow: [import.meta.dirname, THESIS_DIR, GOVERNANCE_DIR] },
  },
  build: { sourcemap: false },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    css: false,
  },
});
