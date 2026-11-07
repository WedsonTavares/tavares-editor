import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// A tela compilada (dist/) é servida pelo próprio servidor do painel, no mesmo endereço da API.
export default defineConfig({
  plugins: [react()],
  build: { outDir: "dist", emptyOutDir: true },
});
