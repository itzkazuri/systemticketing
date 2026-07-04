import { reactRouter } from "@react-router/dev/vite";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");

  const isProd = mode === "production";
  const port = parseInt(env.VITE_DEV_PORT || (isProd ? "3000" : "5173"));

  return {
    plugins: [tailwindcss(), reactRouter()],

    resolve: {
      tsconfigPaths: true,
    },

    server: {
      port,
      strictPort: true,
      hmr: !isProd,
    },

    build: {
      sourcemap: false,
      minify: isProd ? "esbuild" : false,
    },

    logLevel: isProd ? "warn" : "info",

    define: {
      __APP_ENV__: JSON.stringify(env.VITE_APP_ENV || mode),
      __API_BASE_URL__: JSON.stringify(
        env.VITE_API_BASE_URL || "http://localhost:8000"
      ),
      // Matikan console.log di production
      ...(isProd && {
        "console.log": "(() => {})",
        "console.debug": "(() => {})",
        "console.info": "(() => {})",
      }),
    },
  };
});
