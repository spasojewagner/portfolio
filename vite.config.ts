import { defineConfig } from 'vite'

const site = process.env.SITE_URL ?? (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : '')
export default defineConfig({ plugins: [{ name: 'site-url', transformIndexHtml: html => html.replaceAll('%SITE%', site) }] })
