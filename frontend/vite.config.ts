
import { configDefaults, defineConfig } from "vitest/config";
import { loadEnv } from "vite";

import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

import { fileURLToPath } from "node:url";

const srcPath = fileURLToPath(
  new URL("./src", import.meta.url),
);

export default defineConfig(({ mode }) => {
  // Carga las variables de entorno correspondientes al modo.
  const env = loadEnv(mode, process.cwd(), "");

  const apiUrl =
    env.VITE_API_URL ||
    "http://localhost:8000/api/v1";

  return {
    plugins: [
      react(),
      tailwindcss(),
    ],

    resolve: {
      alias: {
        "@": srcPath,
      },
    },

    // Define explícitamente la variable para import.meta.env.
    define: {
      "import.meta.env.VITE_API_URL": JSON.stringify(apiUrl),
    },

    server: {
      host: "0.0.0.0",
      port: 5173,
      strictPort: true,
    },

    test: {
      environment: "jsdom",

      globals: true,

      // Las pruebas de e2e/ son de Playwright (npm run e2e), no de Vitest.
      // Se conservan las exclusiones por defecto y se añade esa carpeta.
      exclude: [...configDefaults.exclude, "e2e/**"],
      
      setupFiles: [
        "./src/test/setup.ts",
      ],

      clearMocks: true,
      restoreMocks: true,
    },
  };
});
