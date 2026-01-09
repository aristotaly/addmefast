import { defineConfig } from "vite"

export default defineConfig({
  build: {
    lib: {
      entry: "src/widget.ts",
      name: "ShopAssistWidget",
      formats: ["iife"],
      fileName: () => "widget.js",
    },
    sourcemap: true,
    emptyOutDir: true,
  },
})

