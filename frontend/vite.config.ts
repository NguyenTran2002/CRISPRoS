import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    // HMR over Docker bind-mount: tell the client to connect back to
    // the host port (5173) since the container's hostname is not
    // resolvable from the browser.
    hmr: {
      host: "localhost",
      port: 5173,
    },
    // File-watch tuning for Docker volumes (polling avoids missed
    // events on macOS bind-mounts).
    watch: {
      usePolling: true,
      interval: 300,
    },
  },
});
