// Built from SITE_URL, so the sitemap address is always this site's own.
export const GET = ({ site }: { site?: URL }) =>
  new Response(`User-agent: *\nAllow: /\n\nSitemap: ${new URL('/sitemap-index.xml', site)}\n`, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
