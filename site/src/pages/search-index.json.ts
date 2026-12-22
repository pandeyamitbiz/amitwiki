// A small static index for the search page: no API call, no database at runtime.
import { allEntities, pages, tools } from '../lib/db';

export async function GET() {
  const items = [
    ...(await allEntities()).map((e) => ({ t: e.name, s: e.summary ?? '', u: `/${e.topic_slug}/${e.slug}`, k: e.type_name })),
    ...(await pages('guide')).map((g) => ({ t: g.title, s: g.seo?.description ?? '', u: `/guides/${g.slug}`, k: 'Guide' })),
    ...(await tools()).map((t) => ({ t: t.name, s: t.config?.summary ?? '', u: `/tools/${t.slug}`, k: 'Tool' })),
  ];
  return new Response(JSON.stringify(items), { headers: { 'Content-Type': 'application/json' } });
}
