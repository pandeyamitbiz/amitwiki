import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// SITE_URL is set in Cloudflare Pages (e.g. https://yourhub.com)
export default defineConfig({
  site: process.env.SITE_URL || 'https://yourhub.com',
  output: 'static',
  trailingSlash: 'never',
  build: { format: 'file' },
  integrations: [sitemap()],
});
