import { defineConfig } from 'vite'

// Set base for GitHub Pages: /<repo-name>/ if hosted under user.github.io/<repo>/
// Replace 'slots.xai' with your repo name or override via VITE_BASE at build time
const base = process.env.VITE_BASE || '/'

export default defineConfig({
  base,
})

